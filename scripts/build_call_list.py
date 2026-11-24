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
from tender_model import decision as D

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
                "work_type": t["work_type"],
                "region": t["region"],
                "earlier_bids": earlier,
            }
        )
    out.sort(key=lambda h: (-h["strength"], -h["earlier_bids"], -h["expected_bidders"]))
    return out[:3]


def bid_cost(con) -> dict[str, float]:
    """Per firm: preparation cost of its bids with six or more bidders, SEK.

    Bid cost = c x contract value per bid (base scenario, c = 0.6%).
    """
    rows = con.execute(
        "SELECT b.firm, t.value, t.n_bidders FROM bids b"
        " JOIN tenders t ON t.publication_number = b.tender_id"
    ).fetchall()
    out: dict[str, float] = {}
    for firm, value, n in rows:
        if value and D.BASE.is_long_shot(n):
            out[firm] = out.get(firm, 0.0) + D.BASE.c * value
    return out


def short_date(iso: str) -> str:
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    _, m, d = iso.split("-")
    return f"{int(d)} {months[int(m) - 1]}"


def now_text(h: dict) -> str:
    """The "why now" sentence: the tender, why it concerns them, and the forecast."""
    deadline = f", deadline {short_date(h['deadline'])}" if h["deadline"] else ""
    if h["strength"] == 2:
        link = (
            f"{h['buyer']} published a tender{deadline}. "
            f"They bid for this buyer {h['earlier_bids']} times before."
        )
    else:
        work = h["work_type"].replace("other construction", "construction")
        link = (
            f"A new {work} tender in {h['region']}{deadline}. "
            f"They bid on {h['earlier_bids']} like it before."
        )
    n = max(2, round(h["expected_bidders"]))
    v = K.verdict(h["expected_bidders"], h["p_six_or_more"])
    forecast = {
        "crowded": f"Forecast: about {n} bidders, likely a long shot.",
        "good": f"Forecast: about {n} bidders, good odds.",
        "average": f"Forecast: about {n} bidders.",
    }[v]
    return f"{link} {forecast}"


def entry(a: dict, tenders, by_buyer, by_cell, costs) -> dict:
    ls = a["long_shots"]
    msek = a["expected_loss_sek"]["base"] / 1e6
    a_hooks = hooks(a["firm"], tenders, by_buyer, by_cell)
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
        "class": K.lead_class(a_hooks[0]["strength"] if a_hooks else None),
        "why_text": K.why_text(a["bands"]),
        "now_text": now_text(a_hooks[0]) if a_hooks else None,
        "now_url": a_hooks[0]["url"] if a_hooks else None,
        "now_verdict": (
            K.verdict(a_hooks[0]["expected_bidders"], a_hooks[0]["p_six_or_more"])
            if a_hooks
            else None
        ),
        "bid_cost_msek": round(costs.get(a["firm"], 0.0) / 1e6, 1),
        "cost_msek": round(msek, 1),
        "bids": a["bids"],
        "wins": a["wins"],
        "long_shots": ls["bids"],
        "long_shot_wins": ls["wins"],
        "this_week": a_hooks,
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
    costs = bid_cost(con)
    con.close()

    tenders = signal["tenders"]
    # A lead is listed only when its own record fits the reason to call.
    regional = [
        entry(a, tenders, by_buyer, by_cell, costs)
        for a in accounts["regional"]
        if K.story_holds(a["bands"])
    ]
    groups = [entry(a, tenders, by_buyer, by_cell, costs) for a in accounts["groups"]]
    # HOT first, then WARM, then COLD; within a class, by what the long shots cost.
    order = {"hot": 0, "warm": 1, "cold": 2}
    regional.sort(key=lambda e: (order[e["class"]], -e["cost_msek"]))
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
