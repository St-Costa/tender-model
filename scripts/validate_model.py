"""Out-of-sample validation for the bid-win model (Day-2 gate).

Train 2024-2025, test 2026 (2023 is pre-eForms: 0 usable tenders).
Compares three predictors on log-loss and Brier score:
strength-only MAP, strength + tender features MAP, and two naive
baselines ("1 in n", Laplace-smoothed historical win rate).
Also writes a reliability (calibration) table for the feature model.

Pass criterion from docs/plan.md: the model must beat both baselines
out of sample. If it does not, that is reported and the European
dispersion work stays the main part.

Usage:
    uv run python scripts/validate_model.py
Reads data/ted.duckdb (built by scripts/build_dataset.py --all).
Writes docs/model/validation.json (git-tracked numbers for the report).
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np

from tender_model import features as F
from tender_model import model as M

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "validation.json"


def load_records(con: duckdb.DuckDBPyConnection, years: list[str]) -> list[dict]:
    """Load tenders with metadata; publication suffix -YEAR is the time split."""
    rows = con.execute(
        "SELECT publication_number, winner, cpv, nuts, buyer, value FROM tenders"
    ).fetchall()
    wanted = {str(y) for y in years}
    records = []
    for pub, winner, cpv, nuts, buyer, value in rows:
        if pub.rsplit("-", 1)[-1] not in wanted:
            continue
        bids = con.execute("SELECT firm FROM bids WHERE tender_id = ?", [pub]).fetchall()
        tenderers = [b[0] for b in bids]
        if winner not in tenderers or len(tenderers) < 2:
            continue
        records.append(
            {
                "tenderers": tenderers,
                "winner": winner,
                "cpv": cpv,
                "nuts": nuts,
                "buyer": buyer,
                "value": value,
            }
        )
    return records


def feat_arrays(records: list[dict], data: M.ChoiceData, profiles: dict) -> list[np.ndarray]:
    out = []
    for r in records:
        X = np.array([F.featurize(r, f, profiles) for f in r["tenderers"]])
        out.append(X)
    return out


def reliability(probs: list, data: M.ChoiceData, bins: int = 5) -> list[dict]:
    all_p, all_y = [], []
    for p, t in zip(probs, data.tenders, strict=False):
        w = t["bidders"].index(t["winner"])
        for i, pi in enumerate(p):
            all_p.append(float(pi))
            all_y.append(1.0 if i == w else 0.0)
    all_p = np.array(all_p)
    all_y = np.array(all_y)
    edges = np.linspace(0, all_p.max() + 1e-9, bins + 1)
    out = []
    for b in range(bins):
        m = (all_p >= edges[b]) & (all_p < edges[b + 1])
        if m.sum() == 0:
            continue
        out.append(
            {
                "bin": [float(edges[b]), float(edges[b + 1])],
                "mean_pred": float(all_p[m].mean()),
                "empirical": float(all_y[m].mean()),
                "n_bids": int(m.sum()),
            }
        )
    return out


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    # 2023 is pre-eForms (0 usable tenders): train on 2024-2025, test on 2026.
    train_rec = load_records(con, ["2024", "2025"])
    test_rec = load_records(con, ["2026"])
    con.close()
    train = M.build_choice_data(train_rec)
    test = M.build_choice_data(test_rec)
    profiles = F.build_profiles(train_rec)
    X_train = feat_arrays(train_rec, train, profiles)
    X_test = feat_arrays(test_rec, test, profiles)

    # Strength-only MAP (original gate).
    theta = M.fit_map(train)
    theta_by_firm = {f: theta[train.index[f]] for f in train.firms}
    theta_test = np.array([theta_by_firm.get(f, 0.0) for f in test.firms])
    _, probs_plain = M.loglik_and_probs(theta_test, test)

    # Strength + features MAP.
    theta_f, beta = M.fit_map_with_features(train, X_train)
    theta_f_by_firm = {f: theta_f[train.index[f]] for f in train.firms}
    probs_feat = M.predict_with_features(
        theta_f, beta, test, X_test, theta_by_firm=theta_f_by_firm
    )

    uni = M.baseline_probs(test, "uniform")
    wins = np.zeros(len(train.firms))
    bids = np.zeros(len(train.firms))
    for t in train.tenders:
        for b in t["bidders"]:
            bids[b] += 1
        wins[t["winner"]] += 1
    # Laplace smoothing so the baseline never predicts p = 0.
    rate = (wins + 0.5) / (bids + 1.0)
    hist = []
    for t in test.tenders:
        firms = [test.firms[b] for b in t["bidders"]]
        r = np.array([rate[train.index[f]] if f in train.index else 0.5 for f in firms])
        r = np.maximum(r, 1e-6)
        hist.append(r / r.sum())

    s_plain, s_feat = M.score(probs_plain, test), M.score(probs_feat, test)
    s_uni, s_hist = M.score(uni, test), M.score(hist, test)
    result = {
        "train_tenders": len(train.tenders),
        "train_firms": len(train.firms),
        "test_tenders": len(test.tenders),
        "test_firms": len(test.firms),
        "model_strength_only": s_plain,
        "model_with_features": s_feat,
        "model": s_feat,
        "uniform": s_uni,
        "history": s_hist,
        "beta": {name: float(v) for name, v in zip(F.FEATURE_NAMES, beta, strict=False)},
        "reliability": reliability(probs_feat, test),
        "passes_gate": bool(
            s_feat["logloss"] < s_uni["logloss"] and s_feat["logloss"] < s_hist["logloss"]
        ),
    }
    OUT.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
