"""Lead list: who to call, why they are a lead, why now, and the angle.

Leads are built from the data: every active account with 5+ bids whose
typical tender (median value) is 50 MSEK or more is a candidate, national
groups as one account each, and it becomes a lead when it has at least one
sales angle (tender_model.calls). All hot and warm leads are listed, plus
the ten cold ones with the most lost bids a year.

Inputs: this week's tenders (docs/output/weekly_signal.json), the
bidding-propensity table (docs/model/propensity.json), the bidding history
and company status (data/ted.duckdb).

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

import build_accounts as BA  # noqa: E402  (sibling script: same brief builder)
import duckdb

from tender_model import award_xml as AX
from tender_model import calls as K
from tender_model import db as store
from tender_model import decision as D
from tender_model import propensity as P
from tender_model import references as R
from tender_model import tenders as T

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
XML = ROOT / "data" / "raw" / "xml_awards"
OUT = ROOT / "docs" / "output"
MODEL = ROOT / "docs" / "model"
# January 2024 to 23 November 2026, in years.
YEARS = 2 + 327 / 365
MIN_BIDS = 5
MAX_COLD = 10
RIVAL_MIN_CHANCE = 0.10
# Bid cost as a share of contract value: the optimistic and conservative scenarios
# (docs/model/thresholds.md), the same range as the EU estimate on the page.
LOW_RATE, HIGH_RATE = D.OPTIMISTIC.c, D.CONSERVATIVE.c
# Published contractor margins (docs/model/thresholds.md): 0.2-4.7%. Above 5% of the
# value won, lost bids almost surely cost more than wins earn; below 2%, almost surely not.
SHARE_HIGH, SHARE_LOW = 0.05, 0.02
# "This year": tenders published in 2026 (to 23 Nov), against 2024-2025.
CURRENT_YEAR = 2026
# Last day of the award data.
DATA_END = dt.date(2026, 11, 23)


def published(pub: str) -> str | None:
    """Publication day of the award notice, from the cached XML (None if not cached)."""
    path = XML / f"{pub.split('#')[0]}.xml"
    return AX.publication_date(path.read_bytes()) if path.exists() else None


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
            "published": published(pub),
        }
        for pub, buyer, cpv, nuts, winner, value, criterion, ddate in rows
    ]
    T.split_lot_values(tenders)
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
    """Rough range of what the lost bids cost to prepare, and its share of the value won.

    Not measured: no data on a company's own bid costs exists in TED. It
    applies the scenario range of bid cost as a share of contract value
    (0.4-1.0%, around the published 0.5-1.0% for Swedish fixed-price
    tenders and the 0.57% UK survey average; docs/model/thresholds.md) to
    the company's median contract value. The value won is wins x the median value of the contracts
    it won. Medians, so one huge framework ceiling does not dominate.

    The share of value won is a detail for the call, not a finding: it rests
    on the bid-cost range, the medians and, when read against a margin, on a
    margin nobody outside the company knows.
    """
    mine = [t for t in tenders if firm in t["tenderers"]]
    values = [t["value"] for t in mine if t["value"]]
    won_values = [t["value"] for t in mine if t["winner"] == firm and t["value"]]
    lost = sum(1 for t in mine if t["winner"] != firm)
    wins = len(mine) - lost
    if not values:
        return None
    median = statistics.median(values)
    low = lost * LOW_RATE * median / 1e6
    high = lost * HIGH_RATE * median / 1e6
    won = wins * statistics.median(won_values) / 1e6 if won_values else 0.0
    return {
        "lost": lost,
        "median_contract_msek": median / 1e6,
        "low_msek": low,
        "high_msek": high,
        "value_won_msek": won,
        "share_low": low / won if won else None,
        "share_high": high / won if won else None,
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
        "firm": firm,
        "name": a["name"],
        "slug": a["slug"],
        "org_id": a["org_id"],
        "class": K.class_of(
            per_year, mk["tenders_per_year"], found, now["chance"] if now else None
        ),
        "urgency_days": K.urgency_days(
            (dt.date.fromisoformat(now["deadline"]) - DATA_END).days
            if now and now["deadline"]
            else None,
            base["last_win"]["days_ago"] if base["last_win"] else None,
            {a["key"] for a in found},
        ),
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
        "lost_cost": ctx["lost_costs"].get(firm),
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
    """Each company's most recent win, dated by the day it became public (the
    award notice), and how long ago. The decision can be weeks earlier: dated
    by it, a win announced last week read as two months old. Falls back to
    the decision date when the notice date is unknown."""
    out: dict[str, dict] = {}
    for t in tenders:
        day = t.get("published") or t["decided"]
        if not day:
            continue
        d = dt.date.fromisoformat(day)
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


def roll_up(tenders: list[dict], names: dict) -> dict[str, str]:
    """Make each national group one account: its entities' bids become the group's.

    Rewrites `tenders` and `names` in place and returns entity -> account.
    No tender has two entities of one group among its bidders, so no bid is
    merged away and every tender keeps its number of bidders.
    """
    counts: Counter = Counter(f for t in tenders for f in t["tenderers"])
    accounts = K.group_accounts(counts, T.group_key)
    for t in tenders:
        t["tenderers"] = [accounts.get(f, f) for f in t["tenderers"]]
        t["winner"] = accounts.get(t["winner"], t["winner"])
    for head in set(accounts.values()):
        if sum(1 for v in accounts.values() if v == head) > 1:
            names[head] = names.get(head, head).split(" ")[0] + " group"
    return accounts


def candidates(con, tenders: list[dict], names: dict, funnel: dict | None = None) -> list[dict]:
    """Every active account with MIN_BIDS+ bids whose typical tender is 50 MSEK or more.

    National groups are one account each (`roll_up` first). Built from the
    data, not from an earlier ranking, so that the list follows the angle
    rules: an account becomes a lead when it has at least one angle.
    """
    status = dict(con.execute("SELECT firm, status FROM company_status").fetchall())
    orgs = dict(con.execute("SELECT firm, org_id FROM firms").fetchall())
    bands: dict[str, dict] = {}
    wins: Counter = Counter()
    bids: Counter = Counter()
    values: dict[str, list] = {}
    for t in tenders:
        band = D.band_of(len(t["tenderers"]))
        for f in t["tenderers"]:
            b = bands.setdefault(
                f, {k: {"bids": 0, "wins": 0} for k in ("2-3", "4-5", "6-9", "10+")}
            )
            b[band]["bids"] += 1
            b[band]["wins"] += int(f == t["winner"])
            bids[f] += 1
            wins[f] += int(f == t["winner"])
            values.setdefault(f, []).append(t["value"])
    out = []
    steps = {"accounts": len(bids), "min_bids": 0, "active": 0}
    for f, n in bids.items():
        if n < MIN_BIDS:
            continue
        steps["min_bids"] += 1
        if status.get(f) == "not active":
            continue
        steps["active"] += 1
        if not K.large_enough(values[f]):
            continue
        name = names.get(f, f)
        out.append(
            {
                "firm": f,
                "name": name,
                "slug": slugify(name),
                "org_id": orgs.get(f),
                "bids": n,
                "wins": wins[f],
                "bands": bands[f],
            }
        )
    if funnel is not None:
        funnel.update(steps, sized=len(out))
    return out


def reference(x: dict, tenders: list[dict], grouped: dict[str, str]) -> dict:
    """The customer story to send the lead, who can introduce, and an opening line."""
    lead = x["name"].removesuffix(" group")
    hook = None
    if any(a["key"] == "just_won" for a in x["angles"]) and x["last_win"]:
        w = x["last_win"]
        hook = f"Congratulations on the {w['buyer']} contract announced {w['date_text']}."
    return R.match(
        x["firm"],
        T.group_key(x["firm"]),
        lead,
        [(w["work"], w["bids"]) for w in x["record"]["work"]],
        tenders,
        account=lambda f: grouped.get(f, f),
        hook=hook,
    )


def slugify(name: str) -> str:
    import re
    import unicodedata

    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def main() -> None:
    accounts = json.loads((OUT / "accounts.json").read_text())
    signal = json.loads((OUT / "weekly_signal.json").read_text())
    prop = json.loads((MODEL / "propensity.json").read_text())
    table = P.Table(prop["table"]["rate"], prop["table"]["pairs"])

    con = duckdb.connect(str(DB), read_only=True)
    tenders, names = load(con)
    con.close()
    firms = len({f for t in tenders for f in t["tenderers"]})
    grouped = roll_up(tenders, names)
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
    new = [dict(t, buyer=t["buyer"]) for t in signal["tenders"] if K.works_contract(t["cpv"])]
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
    con = duckdb.connect(str(DB), read_only=True)
    funnel: dict = {"firms": firms}
    pool = candidates(con, tenders, names, funnel)
    con.close()
    # Average lost bid cost over every candidate account (5+ bids, active, 50 MSEK+).
    ctx["lost_costs"] = {a["firm"]: lost_bid_cost(a["firm"], tenders) for a in pool}
    costs = [c for c in ctx["lost_costs"].values() if c]
    ctx["market"]["lost_cost_low"] = statistics.mean(c["low_msek"] for c in costs)
    ctx["market"]["lost_cost_high"] = statistics.mean(c["high_msek"] for c in costs)
    ctx["market"]["share_high"] = SHARE_HIGH
    ctx["market"]["bid_cost_low"] = LOW_RATE
    ctx["market"]["bid_cost_high"] = HIGH_RATE
    ctx["market"]["share_low"] = SHARE_LOW
    leads = [x for x in (entry(a, ctx) for a in pool) if x["angles"]]
    leads.sort(key=K.sort_key)
    # All hot and warm leads; the strongest cold ones (by lost bids a year).
    cold = sorted((x for x in leads if x["class"] == "cold"), key=lambda x: -x["lost_per_year"])
    shown = [x for x in leads if x["class"] != "cold"] + cold[:MAX_COLD]
    funnel["leads"] = len(leads)
    funnel["classes"] = dict(Counter(x["class"] for x in leads))
    funnel["shown"] = len(shown)
    # Full record per lead, for the brief under the table (same builder as the account list).
    con = duckdb.connect(str(DB), read_only=True)
    records, firm_info = BA.load(con)
    con.close()
    for r in records:
        r["tenderers"] = sorted(grouped.get(f, f) for f in r["tenderers"])
        r["winner"] = grouped.get(r["winner"], r["winner"])
    for head in set(grouped.values()):
        firm_info[head] = firm_info[head] | {"display": names[head]}
    for x in shown:
        x["record"] = BA.account(x["firm"], records, firm_info)
        x |= reference(x, tenders, grouped)
    funnel["references"] = {
        "case_study": dict(
            Counter(x["case_study"]["rule"] if x["case_study"] else "none" for x in shown)
        ),
        "intro": sum(bool(x["intros"]) for x in shown),
    }
    payload = {
        "week": {
            "calls": signal["week"],
            "from": signal["from"],
            "to": signal["to"],
            "tenders": len(new),
        },
        "status_date": accounts["status_date"],
        "market": ctx["market"],
        "propensity_test": prop["test"],
        "leads": shown,
        "funnel": funnel,
    }
    (OUT / "call_list.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    print(json.dumps(ctx["market"], indent=1))
    print(dict(Counter(e["class"] for e in shown)))


if __name__ == "__main__":
    main()
