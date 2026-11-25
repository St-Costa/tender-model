"""Pre-registered Test 3, stage 1: screen crowding candidates on 2026.

Spec: docs/model/preregistration.md (Test 3). Fit on 2024-2025, score on
2026, the split of Test 1: C0 (Test 1 model), C1 (Poisson, same predictors),
C2 (NB with buyer history, region and finer work type). Also the error
floor: the mean absolute error of an oracle that knows each tender's mean.

2026 was used once before (Test 1), so this is a screen; a candidate that
passes it goes to the forward stage (scripts/crowding_forward.py).

Usage:
    uv run python scripts/run_crowding_candidates.py
Reads data/ted.duckdb (table notices_se). Writes docs/model/crowding_candidates.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np

from tender_model import crowding as C
from tender_model import db as store

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "crowding_candidates.json"
COLS = ["estimate", "price_only", "procedure", "framework", "nuts", "cpv", "buyer", "n_tenders"]


def load(con, where: str) -> list[dict]:
    rows = con.execute(
        f"SELECT {', '.join(COLS)} FROM notices_se"
        f" WHERE single_lot AND n_tenders >= 1 AND {where} ORDER BY publication_number"
    ).fetchall()
    out = [dict(zip(COLS, r, strict=True)) for r in rows]
    for r in out:
        r["buyer"] = store.clean_display(r["buyer"]).lower() if r["buyer"] else ""
    return out


def fit_all(train: list[dict]) -> dict:
    """The three candidates fitted on `train`, with what is needed to score new rows."""
    med = C.median_log_estimate(train)
    y = np.array([float(r["n_tenders"]) for r in train])
    hist = C.BuyerHistory.fit([r["buyer"] for r in train], y)
    X = np.array([C.design_row(r, med) for r in train])
    X_ext = np.array([C.extended_row(r, med, hist, own=r["n_tenders"]) for r in train])
    return {
        "median": med,
        "history": hist,
        "C0": C.fit_nb(X, y, med),
        "C1": C.fit_poisson(X, y, med),
        "C2": C.fit_nb(X_ext, y, med),
    }


def design(fitted: dict, rows: list[dict], name: str) -> np.ndarray:
    med = fitted["median"]
    if name == "C2":
        return np.array([C.extended_row(r, med, fitted["history"]) for r in rows])
    return np.array([C.design_row(r, med) for r in rows])


def deciles(mu: np.ndarray, y: np.ndarray) -> list[dict]:
    return [
        {
            "predicted_mean": float(mu[c].mean()),
            "observed_mean": float(y[c].mean()),
            "n_notices": len(c),
        }
        for c in np.array_split(np.argsort(mu), 10)
    ]


def score(fitted: dict, test: list[dict]) -> dict:
    """Every metric of Test 3 for every candidate, differences against C0."""
    y = np.array([float(r["n_tenders"]) for r in test])
    crowded = (y >= 6).astype(float)
    lp, out = {}, {}
    for name in ("C0", "C1", "C2"):
        m, X = fitted[name], design(fitted, test, name)
        lp[name] = m.logpmf(X, y)
        mu = m.mean(X)
        out[name] = {
            "mean_log_score": float(lp[name].mean()),
            "mae": float(np.abs(mu - y).mean()),
            "brier_n_ge_6": float(((m.prob_at_least(X, 6) - crowded) ** 2).mean()),
            "alpha": m.alpha,
            "calibration_by_decile": deciles(mu, y),
            "coefficients": dict(zip(m.features, map(float, m.beta), strict=True)),
        }
    for name in ("C1", "C2"):
        d = lp[name] - lp["C0"]
        ci = C.paired_bootstrap(d, resamples=2000, seed=0)
        out[name]["vs_C0"] = {
            "difference": float(d.mean()),
            "ci95": ci,
            "qualifies": bool(d.mean() > 0 and ci[0] > 0),
        }
    return out


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    train = load(con, "year IN (2024, 2025)")
    test = load(con, "year = 2026")
    con.close()
    fitted = fit_all(train)
    scores = score(fitted, test)

    c0 = fitted["C0"]
    mu = c0.mean(design(fitted, test, "C0"))
    y = np.array([float(r["n_tenders"]) for r in test])
    floor = {
        "oracle_mae_nb": float(C.expected_abs_error(mu, c0.alpha).mean()),
        "oracle_mae_poisson": float(C.expected_abs_error(mu, 0.0).mean()),
        "average_only_mae": float(np.abs(y.mean() - y).mean()),
        "note": "E|Y - mu| with C0's fitted means on 2026: NB with C0's alpha (leftover "
        "spread is noise) and Poisson (all of it explainable). average_only_mae uses the "
        "2026 mean itself, an in-sample reference.",
    }
    qualified = [n for n in ("C1", "C2") if scores[n]["vs_C0"]["qualifies"]]
    selected = max(qualified, key=lambda n: scores[n]["mean_log_score"]) if qualified else None
    result = {
        "spec": "docs/model/preregistration.md#test-3-a-better-crowding-model",
        "train_notices": len(train),
        "test_notices": len(test),
        "candidates": {
            "C0": "Test 1 model (NB2, Test 1 predictors)",
            "C1": "Poisson, Test 1 predictors",
            "C2": "NB2, Test 1 predictors + buyer history + NUTS 2 region + finer CPV",
        },
        "scores": scores,
        "error_floor": floor,
        "selected_for_forward": selected,
    }
    OUT.write_text(json.dumps(result, indent=2))
    print(json.dumps(floor | {"selected": selected}, indent=1))
    for n in ("C0", "C1", "C2"):
        s = scores[n]
        print(
            n,
            round(s["mean_log_score"], 4),
            round(s["mae"], 3),
            round(s["brier_n_ge_6"], 4),
            s.get("vs_C0"),
        )


if __name__ == "__main__":
    main()
