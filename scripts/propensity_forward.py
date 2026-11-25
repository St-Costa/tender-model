"""Pre-registered Test 4, stage 2: bidding chance on tenders after the freeze.

Spec: docs/model/preregistration.md (Test 4). P0 (current table) and P2
(top block merged), both fitted on all of 2026 up to 23 Nov 2026, scored on
usable single-lot awards published after it. Candidates and history as in
production: every company with an earlier bid, counts from every earlier
tender (the new ones included, in publication order).

Pass: P2's top gap (mean predicted minus observed, on the pairs P0 puts at
20% or more) is smaller in size than P0's and its AUC at most 0.005 below.
First reading at 150 tenders, decision at 300.

Usage:
    uv run python scripts/propensity_forward.py
Downloads new awards (shared cache with scripts/forward_test.py). Writes
docs/model/propensity_forward.json.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import duckdb
import numpy as np
from fit_propensity import load_tenders
from forward_test import FREEZE, identity_maps, new_awards, resolve

from tender_model import db as store
from tender_model import propensity as P

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "propensity_forward.json"
FIRST_READING, DECISION = 150, 300


def main() -> None:
    today = dt.date.today()
    con = duckdb.connect(str(DB), read_only=True)
    train = load_tenders(con)
    by_org, by_name = identity_maps(con)
    con.close()

    X, y, years, _ = P.build_rows(train)
    buyer, cell = P.counts_from_rows(X)
    idx = np.flatnonzero(years == 2026)
    p0 = P.fit_table(buyer[idx], cell[idx], y[idx])
    p2 = P.fit_table_merged(buyer[idx], cell[idx], y[idx])

    new = [r for r in (resolve(n, by_org, by_name) for n in new_awards(today)) if r]
    for r in new:
        r["buyer"] = store.clean_display(r["buyer"]).lower() if r["buyer"] else ""
    result = {
        "spec": "docs/model/preregistration.md (Test 4, stage 2)",
        "freeze_date": FREEZE.isoformat(),
        "scored_on": today.isoformat(),
        "test_tenders": len(new),
        "first_reading_at": FIRST_READING,
        "decision_at": DECISION,
        "frozen": {"P0": p0.rate, "P2": p2.rate},
    }
    if len(new) < FIRST_READING:
        result["status"] = f"waiting: {len(new)} of {FIRST_READING} tenders for a first reading"
    else:
        ids = {r["id"] for r in new}
        all_rows = train + new
        Xa, ya, _, _ = P.build_rows(all_rows)
        order = sorted(all_rows, key=lambda r: P.order_key(r["id"]))
        is_new = np.array([order[g]["id"] in ids for g in P.row_tenders(all_rows)])
        b, c = P.counts_from_rows(Xa[is_new])
        yt = ya[is_new]
        pred = {
            name: np.array([t.prob(int(u), int(v)) for u, v in zip(b, c, strict=True)])
            for name, t in (("P0", p0), ("P2", p2))
        }
        top = pred["P0"] >= 0.20
        scores = {
            name: {"auc": P.auc(p, yt), "top_gap": P.top_gap(p, yt, top) if top.any() else None}
            for name, p in pred.items()
        }
        g0, g2 = scores["P0"]["top_gap"], scores["P2"]["top_gap"]
        result["pairs"] = int(is_new.sum())
        result["top_pairs"] = int(top.sum())
        result["scores"] = scores
        result["passes"] = bool(
            g0 is not None
            and abs(g2) < abs(g0)
            and scores["P2"]["auc"] >= scores["P0"]["auc"] - 0.005
        )
        result["status"] = "decision" if len(new) >= DECISION else "first reading"
    OUT.write_text(json.dumps(result, indent=2))
    print(json.dumps({k: v for k, v in result.items() if k != "frozen"}, indent=2))


if __name__ == "__main__":
    main()
