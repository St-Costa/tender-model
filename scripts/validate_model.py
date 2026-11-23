"""Out-of-sample validation for the bid-win model (Day-2 gate).

Fit on 2023-2024, score on 2025-2026. Compares the MAP conditional logit
against two naive baselines ("1 in n" and train historical win rate) on
log-loss and Brier score, plus a reliability (calibration) table.

Pass criterion from docs/plan.md: the model must beat both baselines
out of sample. If it does not, that is reported as the result and the
European dispersion work becomes the main part.

Usage:
    uv run python scripts/validate_model.py
Reads data/ted.duckdb (built by scripts/build_dataset.py --all).
Writes docs/model/validation.json (git-tracked numbers for the report).
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

from tender_model import model as M

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "validation.json"


def load_records(con: duckdb.DuckDBPyConnection, years: list[str]) -> list[dict]:
    """Load parsed tenders whose publication number ends in -YEAR.

    Publication numbers are like "123456-2024": the suffix is the TED
    publication year, a usable time split for out-of-sample validation.
    """
    rows = con.execute("SELECT publication_number, winner FROM tenders").fetchall()
    wanted = {str(y) for y in years}
    by_id = {r[0]: r[1] for r in rows}
    records = []
    for pub, winner in by_id.items():
        year = pub.rsplit("-", 1)[-1]
        if year not in wanted:
            continue
        bids = con.execute("SELECT firm FROM bids WHERE tender_id = ?", [pub]).fetchall()
        tenderers = [b[0] for b in bids]
        if winner not in tenderers or len(tenderers) < 2:
            continue
        records.append({"tenderers": tenderers, "winner": winner})
    return records


def reliability(probs: list, data: M.ChoiceData, bins: int = 5) -> list[dict]:
    import numpy as np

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
    # Align test firms to the train index; unseen firms get theta = mu (0-ish).
    # For the MAP gate this is theta = 0 (prior mean).
    theta = M.fit_map(train)
    theta_by_firm = {f: theta[train.index[f]] for f in train.firms}
    theta_test = __import__("numpy").array([theta_by_firm.get(f, 0.0) for f in test.firms])
    _, probs = M.loglik_and_probs(theta_test, test)
    uni = M.baseline_probs(test, "uniform")
    # Historical baseline on test bidder sets using train win rates:
    import numpy as np

    wins = np.zeros(len(train.firms))
    bids = np.zeros(len(train.firms))
    for t in train.tenders:
        for b in t["bidders"]:
            bids[b] += 1
        wins[t["winner"]] += 1
    # Laplace smoothing: unseen or winless firms get a small but nonzero rate,
    # so the baseline never predicts p = 0 (which would mean infinite log-loss).
    rate = (wins + 0.5) / (bids + 1.0)
    hist = []
    for t in test.tenders:
        firms = [test.firms[b] for b in t["bidders"]]
        r = np.array([rate[train.index[f]] if f in train.index else 0.5 for f in firms])
        r = np.maximum(r, 1e-6)
        hist.append(r / r.sum())

    result = {
        "train_tenders": len(train.tenders),
        "train_firms": len(train.firms),
        "test_tenders": len(test.tenders),
        "test_firms": len(test.firms),
        "model": M.score(probs, test),
        "uniform": M.score(uni, test),
        "history": M.score(hist, test),
        "reliability": reliability(probs, test),
        "passes_gate": bool(
            M.score(probs, test)["logloss"] < M.score(uni, test)["logloss"]
            and M.score(probs, test)["logloss"] < M.score(hist, test)["logloss"]
        ),
    }
    OUT.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
