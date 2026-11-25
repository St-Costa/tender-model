"""Run pre-registered Test 1: can we predict how many tenders a tender gets?

Spec: docs/model/preregistration.md. Fit on Swedish award notices published
in 2024-2025, test on 2026. Pass iff the model's mean log score beats the
intercept-only baseline and the 95% paired bootstrap interval of the
difference excludes zero.

Usage:
    uv run python scripts/run_crowding_test.py
Reads data/ted.duckdb (table notices_se). Writes docs/model/crowding.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np

from tender_model import crowding as C

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "crowding.json"
COLS = ["estimate", "price_only", "procedure", "framework", "nuts", "cpv", "n_tenders", "year"]


def load(con) -> list[dict]:
    rows = con.execute(
        f"SELECT {', '.join(COLS)} FROM notices_se WHERE single_lot AND n_tenders >= 1"
    ).fetchall()
    return [dict(zip(COLS, r, strict=True)) for r in rows]


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    notices = load(con)
    con.close()
    train = [n for n in notices if n["year"] in (2024, 2025)]
    test = [n for n in notices if n["year"] == 2026]
    med = C.median_log_estimate(train)

    def xy(rows):
        X = np.array([C.design_row(r, med) for r in rows])
        y = np.array([float(r["n_tenders"]) for r in rows])
        return X, y

    X_tr, y_tr = xy(train)
    X_te, y_te = xy(test)
    model = C.fit_nb(X_tr, y_tr, med)
    base = C.fit_nb(X_tr[:, :1], y_tr, med)

    lp_model = model.logpmf(X_te, y_te)
    lp_base = base.logpmf(X_te[:, :1], y_te)
    diff = lp_model - lp_base
    ci = C.paired_bootstrap(diff, resamples=2000, seed=0)
    passes = bool(diff.mean() > 0 and ci[0] > 0)

    mu_model = model.mean(X_te)
    mu_base = base.mean(X_te[:, :1])
    crowded = (y_te >= 6).astype(float)
    p6_model = model.prob_at_least(X_te, 6)
    p6_base = base.prob_at_least(X_te[:, :1], 6)

    order = np.argsort(mu_model)
    deciles = []
    for chunk in np.array_split(order, 10):
        deciles.append(
            {
                "predicted_mean": float(mu_model[chunk].mean()),
                "observed_mean": float(y_te[chunk].mean()),
                "n_notices": int(len(chunk)),
            }
        )

    # Descriptive views of the same 2026 test, for the page (not used to decide).
    lo, hi = model.interval(X_te, 0.8)
    inside = (y_te >= lo) & (y_te <= hi)
    p6_bands = []
    for b_lo, b_hi in ((0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 1.01)):
        m = (p6_model >= b_lo) & (p6_model < b_hi)
        p6_bands.append(
            {
                "band": [b_lo, min(b_hi, 1.0)],
                "tenders": int(m.sum()),
                "predicted": float(p6_model[m].mean()) if m.any() else None,
                "observed": float(crowded[m].mean()) if m.any() else None,
            }
        )
    cap = 12
    grid = np.zeros((cap + 1, cap + 1), dtype=int)
    for pm, yy in zip(np.minimum(np.rint(mu_model), cap), np.minimum(y_te, cap), strict=True):
        grid[int(pm), int(yy)] += 1
    views = {
        "p6_calibration": p6_bands,
        "interval80": {
            "coverage": float(inside.mean()),
            "tenders": [
                {"mu": round(float(m), 2), "lo": int(a), "hi": int(b), "n": int(y)}
                for m, a, b, y in zip(mu_model, lo, hi, y_te, strict=True)
            ],
        },
        "predicted_vs_actual": {"cap": cap, "counts": grid.tolist()},
    }

    result = {
        "spec": "docs/model/preregistration.md#test-1-how-many-firms-will-bid-crowding-model",
        "train_notices": len(train),
        "test_notices": len(test),
        "train_mean_n": float(y_tr.mean()),
        "test_mean_n": float(y_te.mean()),
        "primary": {
            "model_mean_log_score": float(lp_model.mean()),
            "baseline_mean_log_score": float(lp_base.mean()),
            "difference": float(diff.mean()),
            "difference_ci95": ci,
            "passes": passes,
        },
        "secondary": {
            "mae_model": float(np.abs(mu_model - y_te).mean()),
            "mae_baseline": float(np.abs(mu_base - y_te).mean()),
            "brier_n_ge_6_model": float(((p6_model - crowded) ** 2).mean()),
            "brier_n_ge_6_baseline": float(((p6_base - crowded) ** 2).mean()),
            "calibration_by_decile": deciles,
        },
        "coefficients": dict(zip(model.features, map(float, model.beta), strict=True)),
        "alpha": model.alpha,
        "median_log_estimate": med,
        "views": views,
    }
    OUT.write_text(json.dumps(result, indent=2))
    print(
        json.dumps({k: result[k] for k in ("train_notices", "test_notices", "primary")}, indent=2)
    )
    print(json.dumps(result["secondary"] | {"coefficients": result["coefficients"]}, indent=2))


if __name__ == "__main__":
    main()
