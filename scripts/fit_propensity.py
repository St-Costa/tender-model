"""Fit and test the bidding-propensity model (who bids on which tender).

Fit on 2024-2025 tenders, test on 2026: AUC, log-loss against a baseline
that knows only how active each company is, and calibration by decile. Then
refit on everything for scoring this week's tenders.

Not pre-registered: added after the other tests, to answer how likely a
lead is to bid on a newly published tender. The test is still out of sample
in time.

Usage:
    uv run python scripts/fit_propensity.py
Writes docs/model/propensity.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np

from tender_model import db as store
from tender_model import propensity as P

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "propensity.json"


def load_tenders(con) -> list[dict]:
    bids: dict[str, list[str]] = {}
    for tid, firm in con.execute("SELECT tender_id, firm FROM bids").fetchall():
        bids.setdefault(tid, []).append(firm)
    rows = con.execute("SELECT publication_number, buyer, cpv, nuts FROM tenders").fetchall()
    return [
        {
            "id": pub,
            "buyer": store.clean_display(buyer).lower() if buyer else "",
            "cpv": cpv,
            "nuts": nuts,
            "tenderers": bids[pub],
        }
        for pub, buyer, cpv, nuts in rows
    ]


def logloss(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def bands(p: np.ndarray, y: np.ndarray) -> list[dict]:
    """Observed bid rate by band of predicted probability."""
    edges = [0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 1.01]
    out = []
    for lo, hi in zip(edges[:-1], edges[1:], strict=True):
        m = (p >= lo) & (p < hi)
        if m.sum():
            out.append(
                {
                    "band": [lo, min(hi, 1.0)],
                    "predicted": float(p[m].mean()),
                    "observed": float(y[m].mean()),
                    "pairs": int(m.sum()),
                }
            )
    return out


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    tenders = load_tenders(con)
    con.close()
    X, y, years, _ = P.build_rows(tenders)
    buyer, cell = P.counts_from_rows(X)
    idx_2026 = np.flatnonzero(years == 2026)
    # Rows are in publication order: first half of 2026 fits, second half tests.
    h1, h2 = idx_2026[: len(idx_2026) // 2], idx_2026[len(idx_2026) // 2 :]

    table = P.fit_table(buyer[h1], cell[h1], y[h1])
    p_table = np.array(
        [table.prob(int(b), int(c)) for b, c in zip(buyer[h2], cell[h2], strict=True)]
    )
    # Comparisons: a logistic regression on the same counts, fitted on 2024-2025,
    # and a baseline that knows only how active each company is.
    train = years <= 2025
    logit = P.fit(X[train], y[train])
    base = P.fit(X[train][:, [0, 3]], y[train])
    # Production: the most recent rows (all of 2026); bidding habits drift over time.
    production = P.fit_table(buyer[idx_2026], cell[idx_2026], y[idx_2026])
    result = {
        "spec": "observed bid rate by (earlier bids for the buyer, earlier bids on the same "
        "work type in the same NUTS 2 region); fit on the first half of 2026, tested on the "
        "second half; production table fitted on all of 2026",
        "pairs": {"fit": len(h1), "test": len(h2)},
        "bids_in_test": int(y[h2].sum()),
        "test": {
            "auc_table": P.auc(p_table, y[h2]),
            "logloss_table": logloss(p_table, y[h2]),
            "auc_logistic_2024_2025": P.auc(logit.prob(X[h2]), y[h2]),
            "auc_activity_only": P.auc(base.prob(X[h2][:, [0, 3]]), y[h2]),
        },
        # The obvious rule a salesperson would use: the company bid for this buyer before.
        "simple_rule": {
            "rule": "earlier bid for the same buyer",
            "pairs": int((buyer[h2] > 0).sum()),
            "bid_rate": float(y[h2][buyer[h2] > 0].mean()),
        },
        "calibration_test": bands(p_table, y[h2]),
        "table": {
            "rows_buyer_bids": [P.bucket_label(i, P.BUYER_BUCKETS) for i in range(4)],
            "cols_work_region_bids": [P.bucket_label(j, P.CELL_BUCKETS) for j in range(4)],
            "rate": production.rate,
            "pairs": production.pairs,
        },
    }
    OUT.write_text(json.dumps(result, indent=2))
    print(json.dumps({k: result[k] for k in ("test", "calibration_test")}, indent=2))


if __name__ == "__main__":
    main()
