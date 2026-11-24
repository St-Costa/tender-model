"""Call list: for each listed company, why to call, what to say, and why now.

Joins the account list (docs/output/accounts.json), this week's tenders
(docs/output/weekly_signal.json) and bidding history (data/ted.duckdb):

- why: the company's own record on crowded tenders, in one sentence;
- contrast: its win rate with few bidders against six or more, when it says
  something (e.g. 13 of 18 vs 5 of 28);
- this week: newly published tenders from a buyer it has bid for at least
  twice, or of the kind of work in the region where it bid at least three
  times;
- opener: a question about how it chooses tenders, built from its numbers.

Nothing here is a prediction about the company; every sentence is a fact
about past bids or a tender published this week.

Usage:
    uv run python scripts/build_call_list.py
Writes docs/output/call_list.json.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import duckdb

from tender_model import calls as K
from tender_model import crowding as C
from tender_model import db as store

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "output"


def history(con) -> tuple[dict[str, Counter], dict[str, Counter]]:
    """Per firm: bids by buyer (lower-cased display) and by (work type, NUTS2)."""
    by_buyer: dict[str, Counter] = {}
    by_cell: dict[str, Counter] = {}
    rows = con.execute(
        "SELECT b.firm, t.buyer, t.cpv, t.nuts FROM bids b"
        " JOIN tenders t ON t.publication_number = b.tender_id"
    ).fetchall()
    for firm, buyer, cpv, nuts in rows:
        if buyer:
            by_buyer.setdefault(firm, Counter())[store.clean_display(buyer).lower()] += 1
        by_cell.setdefault(firm, Counter())[(C.cpv_group(cpv), (nuts or "")[:4])] += 1
    return by_buyer, by_cell


def hooks(firm: str, tenders: list[dict], by_buyer, by_cell) -> list[dict]:
    out = []
    for t in tenders:
        buyer_bids = by_buyer.get(firm, Counter()).get(t["buyer"].lower(), 0)
        nuts2 = (t["nuts"] or "")[:4]
        # A tender placed only as "Sweden" says nothing about the region.
        cell_bids = (
            by_cell.get(firm, Counter()).get((C.cpv_group(t["cpv"]), nuts2), 0)
            if nuts2.startswith("SE") and len(nuts2) == 4
            else 0
        )
        match = K.match_reason(buyer_bids, cell_bids, t["work_type"], t["region"])
        if match is None:
            continue
        reason, strength, earlier = match
        out.append(
            {
                "title": t["title"] or t["id"],
                "buyer": t["buyer"],
                "url": t["url"],
                "deadline": t["deadline"],
                "expected_bidders": t["expected_bidders"],
                "p_six_or_more": t["p_six_or_more"],
                "reason": reason,
                "strength": strength,
                "earlier_bids": earlier,
            }
        )
    out.sort(key=lambda h: (-h["strength"], -h["earlier_bids"], -h["expected_bidders"]))
    return out[:3]


def entry(a: dict, tenders, by_buyer, by_cell) -> dict:
    ls = a["long_shots"]
    msek = a["expected_loss_sek"]["base"] / 1e6
    return {
        "name": a["name"],
        "slug": a["slug"],
        "org_id": a["org_id"],
        "segment": a["segment"],
        "status": a["status"],
        "why": (
            f"Bid on {ls['bids']} tenders with six or more competitors since 2024 "
            f"and won {ls['wins']}."
        ),
        "contrast": K.contrast(a["bands"]),
        "cost_msek": round(msek, 1),
        "bids": a["bids"],
        "wins": a["wins"],
        "long_shots": ls["bids"],
        "long_shot_wins": ls["wins"],
        "this_week": hooks(a["firm"], tenders, by_buyer, by_cell),
        "opener": (
            f"You have bid on {ls['bids']} public tenders with six or more competitors "
            f"since 2024 and won {ls['wins']}. How do you decide which tenders are worth "
            "the bid cost?"
        ),
        "top_buyer": a["top_buyers"][0]["buyer"] if a["top_buyers"] else None,
    }


def main() -> None:
    accounts = json.loads((OUT / "accounts.json").read_text())
    signal = json.loads((OUT / "weekly_signal.json").read_text())
    con = duckdb.connect(str(DB), read_only=True)
    by_buyer, by_cell = history(con)
    con.close()

    tenders = signal["tenders"]
    regional = [entry(a, tenders, by_buyer, by_cell) for a in accounts["regional"]]
    groups = [entry(a, tenders, by_buyer, by_cell) for a in accounts["groups"]]
    # Companies with a reason to call this week first, then by cost.
    regional.sort(key=lambda e: (not e["this_week"], -e["cost_msek"]))
    payload = {
        "week": {"from": signal["from"], "to": signal["to"], "tenders": len(tenders)},
        "status_date": accounts["status_date"],
        "regional": regional,
        "groups": groups,
    }
    (OUT / "call_list.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    with_hook = sum(1 for e in regional if e["this_week"])
    print(f"{len(regional)} regional ({with_hook} with a tender this week), {len(groups)} groups")
    for e in regional[:8]:
        hook = e["this_week"][0]["title"][:50] if e["this_week"] else "-"
        print(f"  {e['name'][:40]:40} {e['cost_msek']:6.1f}  {hook}")


if __name__ == "__main__":
    main()
