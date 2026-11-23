"""Europe: how far the winning bid falls below the estimate as bidders grow.

Model (docs/model/README.md, layer 2): with Gumbel bid noise of scale s, the
winning log bid sits s * (ln n + gamma) below the consensus cost, so
log(winner / estimate) falls linearly in ln(n) with slope -s. The intercept
absorbs how optimistic or pessimistic buyers' estimates are, which differs
by country, so country intercepts are always separate.

Estimators of the slope, all reported (docs/model/results.md):

- median regression with country intercepts (primary: robust to the heavy
  tails of log(winner / estimate), e.g. estimates in the wrong unit);
- OLS with country intercepts;
- OLS on the pooled data with one intercept (the first, naive estimate).

Layer 2b: range-based dispersion (log highest - log lowest) / d2(n) per
country, converted to the same Gumbel scale s for comparison.

Usage:
    uv run python scripts/europe_dispersion.py
Writes docs/model/europe.json.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import duckdb
import numpy as np

from tender_model.dispersion import median_slope_by_group, range_sigma, winner_discount_slope

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "europe.json"
BINS = [(2, 2), (3, 3), (4, 5), (6, 8), (9, 15), (16, None)]
BOOT = 300
SEED = 0
GUMBEL_SD = math.pi / math.sqrt(6)  # sd of a standard Gumbel


def ols_within(x: np.ndarray, y: np.ndarray, g: np.ndarray) -> tuple[float, float]:
    xd, yd = x.copy(), y.copy()
    for k in set(g.tolist()):
        m = g == k
        xd[m] -= x[m].mean()
        yd[m] -= y[m].mean()
    b = float((xd * yd).sum() / (xd**2).sum())
    res = yd - b * xd
    dof = len(y) - len(set(g.tolist())) - 1
    se = float(np.sqrt((res**2).sum() / dof / (xd**2).sum()))
    return b, se


def bootstrap_median_slope(x, y, g, rng) -> list[float]:
    draws = []
    for _ in range(BOOT):
        i = rng.integers(0, len(y), len(y))
        draws.append(median_slope_by_group(x[i], y[i], g[i])[0])
    return [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    rows = con.execute(
        "SELECT country, n_bidders, lowest, highest, estimate, winner_value FROM europe"
    ).fetchall()
    con.close()
    rng = np.random.default_rng(SEED)

    complete_all = [
        r for r in rows if r[1] and r[1] >= 2 and r[4] and r[5] and r[4] > 0 and r[5] > 0
    ]
    # Data rule (docs/data/ted.md): an "estimate" exactly equal to the winning
    # value is the contract value copied after the award (43% of Dutch and 27%
    # of Swedish rows), not an estimate. It carries no information about the
    # discount and pulls every slope towards zero, so it is excluded. Decided
    # after seeing a Dutch median slope of exactly 0; both versions are reported.
    complete = [r for r in complete_all if abs(math.log(r[5] / r[4])) > 1e-9]
    copied = len(complete_all) - len(complete)
    g = np.array([r[0] for r in complete])
    n = np.array([r[1] for r in complete], dtype=float)
    x = np.log(n)
    y = np.log(np.array([r[5] for r in complete]) / np.array([r[4] for r in complete]))
    g_all = np.array([r[0] for r in complete_all])
    x_all = np.log(np.array([r[1] for r in complete_all], dtype=float))
    y_all = np.log(np.array([r[5] for r in complete_all]) / np.array([r[4] for r in complete_all]))

    med_slope, intercepts = median_slope_by_group(x, y, g)
    ols_fe, ols_fe_se = ols_within(x, y, g)
    naive = winner_discount_slope(n, np.exp(y), np.ones_like(y))
    estimators = {
        "median_country_intercepts": {
            "slope": med_slope,
            "ci95": bootstrap_median_slope(x, y, g, rng),
            "note": "primary",
        },
        "ols_country_intercepts": {
            "slope": ols_fe,
            "ci95": [ols_fe - 1.96 * ols_fe_se, ols_fe + 1.96 * ols_fe_se],
        },
        "ols_pooled": {"slope": naive["slope"], "ci95": naive["ci95"]},
        "median_country_intercepts_including_copied": {
            "slope": median_slope_by_group(x_all, y_all, g_all)[0],
            "note": "same as primary, keeping estimates equal to the winning value",
        },
    }

    bins = []
    for lo, hi in BINS:
        m = (n >= lo) & ((n <= hi) if hi else True)
        bins.append(
            {
                "label": f"{lo}" if hi == lo else (f"{lo}+" if hi is None else f"{lo}-{hi}"),
                "ln_n_median": float(np.median(x[m])),
                "median_log_ratio": float(np.median(y[m])),
                "notices": int(m.sum()),
            }
        )

    countries = {}
    for country in sorted(set(r[0] for r in rows)):
        m = g == country
        entry: dict = {
            "notices_used": int(m.sum()),
            "share_estimate_equals_winner": float(np.mean(np.abs(y_all[g_all == country]) < 1e-9))
            if (g_all == country).any()
            else None,
        }
        if m.sum() >= 30:
            ones = np.full(int(m.sum()), country)
            slope, _ = median_slope_by_group(x[m], y[m], ones)
            draws = []
            for _ in range(BOOT):
                i = rng.integers(0, int(m.sum()), int(m.sum()))
                draws.append(median_slope_by_group(x[m][i], y[m][i], ones[i])[0])
            ci = [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]
            entry |= {"median_slope": slope, "ci95": ci, "clear": ci[1] < 0}
        sigmas = []
        for c, nb, low, high, _est, _win in rows:
            if c != country or not (low and high and nb and nb >= 2):
                continue
            try:
                s = range_sigma(float(low), float(high), int(nb))
            except (ValueError, TypeError):
                continue
            if 0 < s < 1.0:
                sigmas.append(s)
        if len(sigmas) >= 30:
            sigma = float(np.median(sigmas))
            entry |= {
                "range_sigma_median": sigma,
                "range_notices": len(sigmas),
                "implied_s": sigma / GUMBEL_SD,
            }
        countries[country] = entry

    implied = [c["implied_s"] for c in countries.values() if "implied_s" in c]
    result = {
        "notices_with_estimate_and_winner": len(complete_all),
        "excluded_estimate_equals_winner": copied,
        "notices_used": len(y),
        "log_ratio_percentiles": dict(
            zip(
                ["p1", "p5", "p50", "p95", "p99"],
                map(float, np.percentile(y, [1, 5, 50, 95, 99])),
                strict=True,
            )
        ),
        "slope_estimators": estimators,
        "intercepts": intercepts,
        "bins": bins,
        "countries": countries,
        "s_comparison": {
            "from_slope": -med_slope,
            "from_range_min": min(implied) if implied else None,
            "from_range_max": max(implied) if implied else None,
        },
    }
    OUT.write_text(json.dumps(result, indent=2))
    print(
        json.dumps({k: result[k] for k in ("slope_estimators", "s_comparison", "bins")}, indent=1)
    )
    print(
        {
            k: (v.get("median_slope"), v.get("ci95"), v.get("implied_s"))
            for k, v in countries.items()
        }
    )


if __name__ == "__main__":
    main()
