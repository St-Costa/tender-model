"""Lead list: who to call, why they are a lead, why now, and the angle.

Joins the account list (docs/output/accounts.json), this week's tenders
(docs/output/weekly_signal.json) and bidding history (data/ted.duckdb).
Rules in tender_model.calls.

Per lead:

- record: tenders priced since 2024, losses, win rate with up to five and
  with six or more bidders, bid cost not earned back (expected loss on long
  shots, base scenario), the competitor that beat it most often;
- this week: the best-matching tender published this week (link,
  publication date, deadline), how often the lead bid for that buyer or that
  kind of work, the forecast number of bidders, and the lead's own win rate
  at that level of crowding;
- angle: the proposition for the call in one line.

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
# January 2024 to 23 November 2026, in years.
YEARS = 2 + 327 / 365


def history(con) -> tuple[dict[str, Counter], dict[str, Counter], dict[str, Counter], dict]:
    """Per firm: bids by buyer, by (work type, NUTS2), winners that beat it; display names."""
    names = dict(con.execute("SELECT firm, display_name FROM firms").fetchall())
    by_buyer: dict[str, Counter] = {}
    by_cell: dict[str, Counter] = {}
    beaten_by: dict[str, Counter] = {}
    rows = con.execute(
        "SELECT b.firm, t.buyer, t.cpv, t.nuts, t.winner FROM bids b"
        " JOIN tenders t ON t.publication_number = b.tender_id"
    ).fetchall()
    for firm, buyer, cpv, nuts, winner in rows:
        if buyer:
            by_buyer.setdefault(firm, Counter())[store.clean_display(buyer).lower()] += 1
        by_cell.setdefault(firm, Counter())[(C.cpv_group(cpv), (nuts or "")[:4])] += 1
        if winner != firm:
            beaten_by.setdefault(firm, Counter())[winner] += 1
    return by_buyer, by_cell, beaten_by, names


def best_tender(firm: str, tenders: list[dict], by_buyer, by_cell) -> dict | None:
    """This week's tender that concerns the firm most: own buyer first, then own work."""
    found = []
    for t in tenders:
        buyer_bids = by_buyer.get(firm, Counter()).get(t["buyer"].lower(), 0)
        nuts2 = (t["nuts"] or "")[:4]
        # A tender placed only as "Sweden" says nothing about the region.
        cell_bids = (
            by_cell.get(firm, Counter()).get((C.cpv_group(t["cpv"]), nuts2), 0)
            if nuts2.startswith("SE") and len(nuts2) == 4
            else 0
        )
        match = K.match_reason(buyer_bids, cell_bids)
        if match:
            found.append((match[0], match[1], t))
    if not found:
        return None
    strength, earlier, t = sorted(found, key=lambda m: (-m[0], -m[1]))[0]
    return {"strength": strength, "earlier_bids": earlier, "tender": t}


def entry(a: dict, tenders, by_buyer, by_cell, beaten_by, names) -> dict:
    rates = K.win_rates(a["bands"])
    rival = None
    if beaten_by.get(a["firm"]):
        r, times = beaten_by[a["firm"]].most_common(1)[0]
        if times >= 2:
            rival = {"name": names.get(r, r), "times": times}
    hit = best_tender(a["firm"], tenders, by_buyer, by_cell)
    now = None
    if hit:
        t = hit["tender"]
        crowded = t["expected_bidders"] >= K.CROWDED - 0.5
        band = rates["crowded"] if crowded else rates["few"]
        now = {
            "buyer": t["buyer"],
            "url": t["url"],
            "published": t["published"],
            "deadline": t["deadline"],
            "strength": hit["strength"],
            "earlier_bids": hit["earlier_bids"],
            "work_type": t["work_type"].replace("other construction", "construction"),
            "region": t["region"],
            "expected_bidders": t["expected_bidders"],
            "crowded": crowded,
            "their_rate": band["rate"],
            "their_rate_bids": band["bids"],
        }
    return {
        "name": a["name"],
        "slug": a["slug"],
        "org_id": a["org_id"],
        "class": K.lead_class(hit["strength"] if hit else None),
        "bids": a["bids"],
        "per_year": round(a["bids"] / YEARS),
        "lost": a["bids"] - a["wins"],
        "loss_rate": (a["bids"] - a["wins"]) / a["bids"],
        "few": rates["few"],
        "crowded": rates["crowded"],
        "cost_msek": round(a["expected_loss_sek"]["base"] / 1e6, 1),
        "rival": rival,
        "now": now,
        "angle": K.angle(now["expected_bidders"] if now else None, rates["crowded"]["rate"]),
    }


def main() -> None:
    accounts = json.loads((OUT / "accounts.json").read_text())
    signal = json.loads((OUT / "weekly_signal.json").read_text())
    con = duckdb.connect(str(DB), read_only=True)
    by_buyer, by_cell, beaten_by, names = history(con)
    con.close()

    tenders = signal["tenders"]
    args = (tenders, by_buyer, by_cell, beaten_by, names)
    regional = [entry(a, *args) for a in accounts["regional"]]
    groups = [entry(a, *args) for a in accounts["groups"]]
    order = {"hot": 0, "warm": 1, "cold": 2}
    regional.sort(key=lambda e: (order[e["class"]], -e["bids"]))
    payload = {
        "week": {"from": signal["from"], "to": signal["to"], "tenders": len(tenders)},
        "status_date": accounts["status_date"],
        "regional": regional,
        "groups": groups,
    }
    (OUT / "call_list.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    counts = Counter(e["class"] for e in regional)
    print(f"{len(regional)} leads: {dict(counts)}; {len(groups)} groups")


if __name__ == "__main__":
    main()
