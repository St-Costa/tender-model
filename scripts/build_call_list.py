"""Lead list: who to call, why they are a lead, why now, and the angle.

Joins the account list (docs/output/accounts.json), this week's tenders
(docs/output/weekly_signal.json), the bidding-propensity table
(docs/model/propensity.json) and the bidding history (data/ted.duckdb).

Per lead:

- record, each figure against the average of companies with 5+ bids:
  tenders a year, share lost, win rate with up to five and with six or
  more bidders; an estimate of the bid cost spent on lost tenders (lost
  bids x 0.6% of the company's median contract value);
- this week: the new tender the company is most likely to bid on, with the
  chance it bids (propensity table), why (earlier bids for the buyer and
  on that work in that region), the bidder forecast and the company's win
  rate at that level; the competitor that beat it most often, only if that
  competitor is also likely to bid;
- angles and class: tender_model.calls (angles, class_of).

Usage:
    uv run python scripts/build_call_list.py
Writes docs/output/call_list.json.
"""

from __future__ import annotations

import datetime as dt
import json
import statistics
from collections import Counter
from pathlib import Path

import duckdb

from tender_model import calls as K
from tender_model import db as store
from tender_model import decision as D
from tender_model import propensity as P

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "output"
MODEL = ROOT / "docs" / "model"
# January 2024 to 23 November 2026, in years.
YEARS = 2 + 327 / 365
MIN_BIDS = 5
RIVAL_MIN_CHANCE = 0.10
# Bid cost as a share of contract value: published range (docs/model/thresholds.md).
LOW_RATE, HIGH_RATE = 0.005, 0.010
# "This year": tenders published in 2026 (to 23 Nov), against 2024-2025.
CURRENT_YEAR = 2026
# Last day of the award data.
DATA_END = dt.date(2026, 11, 23)


def load(con) -> tuple[list[dict], dict]:
    names = dict(con.execute("SELECT firm, display_name FROM firms").fetchall())
    bids: dict[str, list[str]] = {}
    for tid, firm in con.execute("SELECT tender_id, firm FROM bids").fetchall():
        bids.setdefault(tid, []).append(firm)
    rows = con.execute(
        "SELECT publication_number, buyer, cpv, nuts, winner, value, criterion, decision_date"
        " FROM tenders"
    ).fetchall()
    tenders = [
        {
            "id": pub,
            "buyer": store.clean_display(buyer).lower() if buyer else "",
            "cpv": cpv,
            "nuts": nuts,
            "winner": winner,
            "value": value,
            "tenderers": bids[pub],
            "buyer_name": store.clean_display(buyer) if buyer else "",
            "quality": criterion in ("quality", "cost"),
            "decided": (ddate or "")[:10] or None,
        }
        for pub, buyer, cpv, nuts, winner, value, criterion, ddate in rows
    ]
    return tenders, names


def market(tenders: list[dict]) -> dict:
    """Averages that give each lead's figures a meaning."""
    per_firm: Counter = Counter()
    wins: Counter = Counter()
    few = {"w": 0, "b": 0}
    many = {"w": 0, "b": 0}
    for t in tenders:
        n = len(t["tenderers"])
        side = many if D.BASE.is_long_shot(n) else few
        side["b"] += n
        side["w"] += 1
        for f in t["tenderers"]:
            per_firm[f] += 1
            wins[f] += int(f == t["winner"])
    active = [f for f, k in per_firm.items() if k >= MIN_BIDS]
    return {
        "tenders_per_year": statistics.mean(per_firm[f] for f in active) / YEARS,
        "loss_rate": 1 - sum(wins[f] for f in active) / sum(per_firm[f] for f in active),
        "win_rate_few": few["w"] / few["b"],
        "win_rate_crowded": many["w"] / many["b"],
        "companies": len(active),
        "quality_share": sum(len(t["tenderers"]) for t in tenders if t["quality"])
        / sum(len(t["tenderers"]) for t in tenders),
    }


def lost_bid_cost(firm: str, tenders: list[dict]) -> dict | None:
    """Rough range of what the lost bids cost to prepare.

    Not measured: no data on a company's own bid costs exists in TED. It
    applies the published range of bid cost as a share of contract value
    (0.5-1.0% for Swedish fixed-price tenders, interview study; 0.57% UK
    survey average; docs/model/thresholds.md) to the company's median
    contract value (the median, so one huge framework does not dominate).
    """
    values = [t["value"] for t in tenders if firm in t["tenderers"] and t["value"]]
    lost = sum(1 for t in tenders if firm in t["tenderers"] and t["winner"] != firm)
    if not values:
        return None
    median = statistics.median(values)
    return {
        "lost": lost,
        "median_contract_msek": median / 1e6,
        "low_msek": lost * LOW_RATE * median / 1e6,
        "high_msek": lost * HIGH_RATE * median / 1e6,
    }


def chance(hist: P.History, table: P.Table, firm: str, t: dict) -> tuple[float, int, int]:
    cell = P.cell_of(t)
    b = hist.by_buyer.get(firm, Counter()).get(t["buyer"].lower(), 0)
    c = hist.by_cell.get(firm, Counter()).get(cell, 0)
    return table.prob(b, c), b, c


def period(outcomes: list[tuple[int, bool]], recent: bool) -> dict:
    """Bids and win rate in the current year (recent) or the years before."""
    sel = [w for y, w in outcomes if (y == CURRENT_YEAR) == recent]
    return {"bids": len(sel), "wins": sum(sel), "rate": sum(sel) / len(sel) if sel else None}


def entry(a: dict, ctx: dict) -> dict:
    rates = K.win_rates(a["bands"])
    firm = a["firm"]
    mk = ctx["market"]
    per_year = a["bids"] / YEARS
    lost = a["bids"] - a["wins"]
    base = {
        "per_year": per_year,
        "avg_per_year": mk["tenders_per_year"],
        "loss_rate": lost / a["bids"],
        "avg_loss": mk["loss_rate"],
        "lost_per_year": lost / YEARS,
        "few_rate": rates["few"]["rate"],
        "few_bids": rates["few"]["bids"],
        "avg_few": mk["win_rate_few"],
        "crowded_rate": rates["crowded"]["rate"],
        "avg_crowded": mk["win_rate_crowded"],
        "crowded_bids": rates["crowded"]["bids"],
        "bids": a["bids"],
        "quality_share": ctx["quality_share"].get(firm, 0.0),
        "last_win": ctx["last_win"].get(firm),
        "recent": period(ctx["outcomes"].get(firm, []), recent=True),
        "earlier": period(ctx["outcomes"].get(firm, []), recent=False),
    }
    # The tender of the week: among those they may bid on (10%+), the one that
    # gives the strongest angle, then the most likely.
    best = None
    for t in ctx["new"]:
        p, b, c = chance(ctx["hist"], ctx["table"], firm, t)
        if p < K.WARM:
            continue
        now = {
            "expected_bidders": t["expected_bidders"],
            "crowded": t["expected_bidders"] >= K.CROWDED - 0.5,
            "buyer_bids": b,
            "buyer_wins": ctx["buyer_wins"].get(firm, Counter()).get(t["buyer"].lower(), 0),
        }
        found = K.angles(base | {"now": now})
        tied = bool(found) and found[0]["key"] in K.TIED_TO_TENDER
        key = (tied, p)
        if best is None or key > best[0]:
            best = (key, p, b, c, t, now, found)
    if best:
        _, p, b, c, t, now_f, found = best
        rival = None
        for r, times in ctx["beaten_by"].get(firm, Counter()).most_common(5):
            if times < 2:
                break
            pr, _, _ = chance(ctx["hist"], ctx["table"], r, t)
            if pr >= K.WARM:
                rival = {"name": ctx["names"].get(r, r), "times": times, "chance": pr}
                break
        crowded = now_f["crowded"]
        now = {
            "buyer": t["buyer"],
            "url": t["url"],
            "published": t["published"],
            "deadline": t["deadline"],
            "chance": p,
            "buyer_bids": b,
            "buyer_wins": now_f["buyer_wins"],
            "buyer_avg_bids": ctx["buyer_avg"].get(t["buyer"].lower()),
            "work_region_bids": c,
            "expected_bidders": t["expected_bidders"],
            "crowded": crowded,
            "their_rate": (rates["crowded"] if crowded else rates["few"])["rate"],
            "avg_rate": mk["win_rate_crowded" if crowded else "win_rate_few"],
            "rival": rival,
        }
    else:
        now, found = None, K.angles(base | {"now": None})
    return {
        "name": a["name"],
        "slug": a["slug"],
        "org_id": a["org_id"],
        "class": K.class_of(per_year, mk["tenders_per_year"], found),
        "angles": found,
        "bids": a["bids"],
        "per_year": per_year,
        "lost": lost,
        "loss_rate": lost / a["bids"],
        "lost_per_year": lost / YEARS,
        "recent": base["recent"],
        "last_win": base["last_win"],
        "quality_share": base["quality_share"],
        "earlier": base["earlier"],
        "few": rates["few"],
        "crowded": rates["crowded"],
        "lost_cost": lost_bid_cost(firm, ctx["tenders"]),
        "now": now,
    }


def quality_share(tenders: list[dict]) -> dict[str, float]:
    """Share of each company's bids in tenders scored on quality or cost, not price only."""
    q: Counter = Counter()
    n: Counter = Counter()
    for t in tenders:
        for f in t["tenderers"]:
            n[f] += 1
            q[f] += int(t["quality"])
    return {f: q[f] / n[f] for f in n}


def last_wins(tenders: list[dict]) -> dict[str, dict]:
    """Each company's most recent win with a decision date, and how long ago."""
    out: dict[str, dict] = {}
    for t in tenders:
        if not t["decided"]:
            continue
        d = dt.date.fromisoformat(t["decided"])
        prev = out.get(t["winner"])
        if prev is None or d > prev["d"]:
            out[t["winner"]] = {"d": d, "buyer": t["buyer_name"], "id": t["id"]}
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    return {
        f: {
            "buyer": v["buyer"],
            "date": v["d"].isoformat(),
            "date_text": f"{v['d'].day} {months[v['d'].month - 1]}",
            "days_ago": (DATA_END - v["d"]).days,
            "url": "https://ted.europa.eu/en/notice/-/detail/" + v["id"].split("#")[0],
        }
        for f, v in out.items()
    }


def buyer_average(hist: P.History) -> dict[str, float]:
    totals: Counter = Counter()
    firms: Counter = Counter()
    for counts in hist.by_buyer.values():
        for buyer, k in counts.items():
            totals[buyer] += k
            firms[buyer] += 1
    return {b: totals[b] / firms[b] for b in totals}


def main() -> None:
    accounts = json.loads((OUT / "accounts.json").read_text())
    signal = json.loads((OUT / "weekly_signal.json").read_text())
    prop = json.loads((MODEL / "propensity.json").read_text())
    table = P.Table(prop["table"]["rate"], prop["table"]["pairs"])

    con = duckdb.connect(str(DB), read_only=True)
    tenders, names = load(con)
    con.close()
    hist = P.History.empty()
    beaten_by: dict[str, Counter] = {}
    buyer_wins: dict[str, Counter] = {}
    outcomes: dict[str, list[bool]] = {}
    for t in sorted(tenders, key=lambda r: P.order_key(r["id"])):
        for f in sorted(t["tenderers"]):
            hist.add(f, t["buyer"], P.cell_of(t))
            won = f == t["winner"]
            outcomes.setdefault(f, []).append((P.order_key(t["id"])[0], won))
            if won:
                buyer_wins.setdefault(f, Counter())[t["buyer"]] += 1
            else:
                beaten_by.setdefault(f, Counter())[t["winner"]] += 1
    new = [dict(t, buyer=t["buyer"]) for t in signal["tenders"]]
    ctx = {
        "new": new,
        "hist": hist,
        "table": table,
        "beaten_by": beaten_by,
        "buyer_wins": buyer_wins,
        "outcomes": outcomes,
        "quality_share": quality_share(tenders),
        "last_win": last_wins(tenders),
        # Average earlier bids per buyer among companies that bid for it at least once.
        "buyer_avg": buyer_average(hist),
        "names": names,
        "tenders": tenders,
        "market": market(tenders),
    }
    regional = [entry(a, ctx) for a in accounts["regional"]]
    groups = [entry(a, ctx) for a in accounts["groups"]]
    regional.sort(key=K.sort_key)
    payload = {
        "week": {"from": signal["from"], "to": signal["to"], "tenders": len(new)},
        "status_date": accounts["status_date"],
        "market": ctx["market"],
        "propensity_test": prop["test"],
        "regional": regional,
        "groups": groups,
    }
    (OUT / "call_list.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    print(json.dumps(ctx["market"], indent=1))
    print(dict(Counter(e["class"] for e in regional)))


if __name__ == "__main__":
    main()
