"""Pre-registered Test 4, stage 1: bidding chance above 20%.

Spec: docs/model/preregistration.md (Test 4). Same split as
scripts/fit_propensity.py (first half of 2026 fits, second half tests).
Candidates: P0 (current table), P1 (empirical Bayes shrinkage to the row),
P2 (top block merged), P3 (P0 + isotonic map fitted out of fold).

Also the diagnostics: pairs and bid rate per cell in each half.

Usage:
    uv run python scripts/run_propensity_candidates.py
Writes docs/model/propensity_candidates.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np
from fit_propensity import load_tenders, logloss

from tender_model import propensity as P

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "propensity_candidates.json"


def pair_logloss(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def tender_bootstrap(d: np.ndarray, groups: np.ndarray, resamples=2000, seed=0) -> list[float]:
    """95% interval of the mean per-pair difference, resampling whole tenders."""
    ids, inv = np.unique(groups, return_inverse=True)
    sums = np.bincount(inv, weights=d)
    counts = np.bincount(inv).astype(float)
    rng = np.random.default_rng(seed)
    means = []
    for _ in range(resamples):
        k = rng.integers(0, len(ids), len(ids))
        means.append(sums[k].sum() / counts[k].sum())
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def cells(buyer, cell, y) -> dict:
    bids, pairs = P._cell_counts(buyer, cell, y)
    return {
        "pairs": pairs.astype(int).tolist(),
        "bids": bids.astype(int).tolist(),
        "rate": np.where(pairs > 0, bids / np.maximum(pairs, 1), np.nan).round(4).tolist(),
    }


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    tenders = load_tenders(con)
    con.close()
    X, y, years, _ = P.build_rows(tenders)
    groups = P.row_tenders(tenders)
    buyer, cell = P.counts_from_rows(X)
    idx = np.flatnonzero(years == 2026)
    h1, h2 = idx[: len(idx) // 2], idx[len(idx) // 2 :]

    def score_table(t: P.Table, rows) -> np.ndarray:
        return np.array(
            [t.prob(int(b), int(c)) for b, c in zip(buyer[rows], cell[rows], strict=True)]
        )

    p0_table = P.fit_table(buyer[h1], cell[h1], y[h1])
    p1_table, m = P.fit_table_eb(buyer[h1], cell[h1], y[h1])
    p2_table = P.fit_table_merged(buyer[h1], cell[h1], y[h1])
    p3_table, iso = P.fit_table_isotonic(buyer[h1], cell[h1], y[h1])
    preds = {
        "P0": score_table(p0_table, h2),
        "P1": score_table(p1_table, h2),
        "P2": score_table(p2_table, h2),
        "P3": iso(score_table(p3_table, h2)),
    }
    yt, gt = y[h2], groups[h2]
    top = preds["P0"] >= 0.20
    ll0 = pair_logloss(preds["P0"], yt)
    auc0 = P.auc(preds["P0"], yt)
    gap0 = P.top_gap(preds["P0"], yt, top)
    scores = {}
    for name, p in preds.items():
        s = {
            "auc": P.auc(p, yt),
            "logloss": logloss(p, yt),
            "top_gap": P.top_gap(p, yt, top),
            "pairs_at_20_or_more": int((p >= 0.20).sum()),
            # Calibration on the pairs this candidate itself puts at 20%+ (descriptive).
            "own_top": {
                "predicted": float(p[p >= 0.20].mean()),
                "observed": float(yt[p >= 0.20].mean()),
            },
        }
        if name != "P0":
            d = pair_logloss(p, yt) - ll0
            ci = tender_bootstrap(d, gt)
            s["logloss_vs_P0"] = {"difference": float(d.mean()), "ci95": ci}
            s["qualifies"] = bool(
                abs(s["top_gap"]) < abs(gap0) and s["auc"] >= auc0 - 0.005 and ci[0] <= 0
            )
        scores[name] = s
    qualified = [n for n in ("P1", "P2", "P3") if scores[n]["qualifies"]]
    selected = min(qualified, key=lambda n: abs(scores[n]["top_gap"])) if qualified else None

    result = {
        "spec": "docs/model/preregistration.md#test-4-bidding-chance-above-20",
        "pairs": {"fit": len(h1), "test": len(h2)},
        "bids_in_test": int(yt.sum()),
        "top_pairs": int(top.sum()),
        "top_observed": float(yt[top].mean()),
        "eb_prior_strength": m,
        "isotonic_map": {"x": iso.x.tolist(), "y": iso.y.tolist()},
        "scores": scores,
        "selected_for_forward": selected,
        "tables_fit_half": {
            "P0": p0_table.rate,
            "P1": p1_table.rate,
            "P2": p2_table.rate,
        },
        "diagnostics": {
            "rows_buyer_bids": [P.bucket_label(i, P.BUYER_BUCKETS) for i in range(4)],
            "cols_work_region_bids": [P.bucket_label(j, P.CELL_BUCKETS) for j in range(4)],
            "first_half": cells(buyer[h1], cell[h1], y[h1]),
            "second_half": cells(buyer[h2], cell[h2], y[h2]),
        },
    }
    OUT.write_text(json.dumps(result, indent=2))
    print(
        json.dumps(
            {
                k: result[k]
                for k in (
                    "top_pairs",
                    "top_observed",
                    "eb_prior_strength",
                    "scores",
                    "selected_for_forward",
                )
            },
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
