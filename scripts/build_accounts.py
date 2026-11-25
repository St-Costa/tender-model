"""Account list and one-page briefs: who bids on long shots, and what it costs.

Built on the main finding (docs/model/results.md): once the bidders are
known, the chance of winning is close to 1/n. So no fitted model is needed
here, only the rule in tender_model.decision: a bid is a long shot when
1/n < c/M (six or more bidders at the base scenario).

Descriptive, on every usable Swedish tender from 2024 to 23 Nov 2026. Firms
with at least MIN_BIDS bids are ranked by the expected loss of their long
shots at the base scenario, among firms with at least MIN_LONG_SHOTS long
shots (a habit, not one very large tender). National groups are listed apart from regional
and mid-size firms, because they are a different sale.

Usage:
    uv run python scripts/build_accounts.py
Writes docs/output/accounts.json and docs/output/briefs/*.md.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import duckdb

from tender_model import calls as K
from tender_model import db as store
from tender_model import decision as D
from tender_model import tenders as T

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT_DIR = ROOT / "docs" / "output"
BRIEFS = OUT_DIR / "briefs"

MIN_BIDS = 5
# Listed only with a habit of long shots, not one: a single very large tender
# would otherwise put a firm with one long shot near the top.
MIN_LONG_SHOTS = 5
TOP_REGIONAL = 20
TOP_GROUPS = 6
# Construction groups with national coverage, listed apart: a group-level sale.
NATIONAL_GROUPS = K.NATIONAL_GROUPS
PERIOD = "January 2024 – 23 November 2026"


def ted_url(publication_number: str) -> str:
    return f"https://ted.europa.eu/en/notice/-/detail/{publication_number.split('#')[0]}"


def slug(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def msek(x: float) -> str:
    return f"{x / 1e6:,.1f}"


def load(con) -> tuple[list[dict], dict[str, dict]]:
    firms = {
        f: {"display": d, "org_id": o, "status": "unknown", "reason": "", "since": None}
        for f, d, o in con.execute("SELECT firm, display_name, org_id FROM firms").fetchall()
    }
    # Company status from Bolagsverket (scripts/company_status.py), if built.
    tables = {
        t for (t,) in con.execute("SELECT table_name FROM information_schema.tables").fetchall()
    }
    if "company_status" not in tables:
        raise SystemExit("run scripts/company_status.py first (company status gate)")
    for f, status, reason, since, file_date in con.execute(
        "SELECT firm, status, reason, since, file_date FROM company_status"
    ).fetchall():
        firms[f] |= {"status": status, "reason": reason, "since": since, "file_date": file_date}
    bids: dict[str, list[str]] = {}
    for tid, firm in con.execute("SELECT tender_id, firm FROM bids").fetchall():
        bids.setdefault(tid, []).append(firm)
    rows = con.execute(
        "SELECT publication_number, winner, buyer, value, decision_date, cpv FROM tenders"
    ).fetchall()
    records = [
        {
            "id": pub,
            "tenderers": sorted(bids[pub]),
            "winner": winner,
            "buyer": store.clean_display(buyer) if buyer else None,
            "value": value,
            "date": (ddate or "")[:10] or None,
            "year": T.notice_year(pub),
            "cpv": cpv,
        }
        for pub, winner, buyer, value, ddate, cpv in rows
    ]
    T.split_lot_values(records)
    return records, firms


# Work type by the first four CPV digits; codes not listed fall under "Other".
WORK = {
    "4500": "General construction",
    "4520": "General construction",
    "4521": "Buildings",
    "4522": "Engineering structures",
    "4523": "Roads, rail, pipelines",
    "4524": "Water works",
    "4525": "Plants",
    "4526": "Roofing, special trades",
    "4530": "Installation",
    "4531": "Installation",
    "4532": "Installation",
    "4533": "Installation",
    "4540": "Finishing",
    "4541": "Finishing",
    "4542": "Finishing",
    "4543": "Finishing",
    "4544": "Finishing",
    "4545": "Finishing",
    "4511": "Site preparation",
}


def work_type(cpv: str | None) -> str:
    return WORK.get((cpv or "")[:4], "Other")


def segment(firm: str) -> str:
    return "national group" if T.group_key(firm) in NATIONAL_GROUPS else "regional / mid-size"


def account(firm: str, records: list[dict], firms: dict[str, dict]) -> dict:
    mine = [r for r in records if firm in r["tenderers"]]
    bands = {
        band: {"bids": 0, "wins": 0, "expected": 0.0} for band in map(D.band_of, (2, 4, 6, 10))
    }
    long_shots = []
    for r in mine:
        n = len(r["tenderers"])
        b = bands[D.band_of(n)]
        b["bids"] += 1
        b["wins"] += int(r["winner"] == firm)
        b["expected"] += 1 / n
        if D.BASE.is_long_shot(n):
            long_shots.append(r)
    cost = {
        s.name: sum(s.expected_loss(len(r["tenderers"]), r["value"]) for r in mine)
        for s in D.SCENARIOS
    }
    buyers = Counter(r["buyer"] for r in mine if r["buyer"])
    buyer_wins = Counter(r["buyer"] for r in mine if r["buyer"] and r["winner"] == firm)
    recent = sorted(long_shots, key=lambda r: (r["date"] or "", r["id"]), reverse=True)[:3]
    # One line per notice: the lots of a multi-lot notice share date, buyer and bidders.
    lots = Counter(T.notice_of(r["id"]) for r in mine)
    by_notice = {T.notice_of(r["id"]): r for r in sorted(mine, key=lambda r: r["id"], reverse=True)}
    latest = sorted(by_notice.values(), key=lambda r: (r["date"] or "", r["id"]), reverse=True)[:4]
    work = Counter(work_type(r.get("cpv")) for r in mine)
    work_wins = Counter(work_type(r.get("cpv")) for r in mine if r["winner"] == firm)
    beaten_by = Counter(r["winner"] for r in mine if r["winner"] != firm)
    return {
        "firm": firm,
        "name": firms[firm]["display"],
        "org_id": firms[firm]["org_id"],
        "segment": segment(firm),
        "status": firms[firm]["status"],
        "status_reason": firms[firm]["reason"],
        "status_since": firms[firm]["since"],
        "status_date": firms[firm].get("file_date"),
        "slug": slug(firms[firm]["display"]),
        "bids": len(mine),
        "wins": sum(r["winner"] == firm for r in mine),
        "expected_wins": round(sum(1 / len(r["tenderers"]) for r in mine), 1),
        "bands": {k: v | {"expected": round(v["expected"], 1)} for k, v in bands.items()},
        "long_shots": {
            "bids": len(long_shots),
            "wins": sum(r["winner"] == firm for r in long_shots),
            "expected_wins": round(sum(1 / len(r["tenderers"]) for r in long_shots), 1),
            "with_value": sum(1 for r in long_shots if r["value"]),
        },
        "expected_loss_sek": {k: round(v) for k, v in cost.items()},
        "top_buyers": [
            {"buyer": b, "bids": k, "wins": buyer_wins[b]} for b, k in buyers.most_common(3)
        ],
        "competitors": [
            {"name": firms[c]["display"], "times": k}
            for c, k in D.usual_competitors(firm, records, top=5)
        ],
        "work": [{"work": w, "bids": k, "wins": work_wins[w]} for w, k in work.most_common(3)],
        "beaten_by": [
            {"name": firms[c]["display"], "times": k} for c, k in beaten_by.most_common(3)
        ],
        "recent": [
            {
                "date": r["date"],
                "buyer": r["buyer"],
                "bidders": len(r["tenderers"]),
                "lots": lots[T.notice_of(r["id"])],
                "won": r["winner"] == firm,
                "url": ted_url(r["id"]),
            }
            for r in latest
        ],
        "recent_long_shots": [
            {
                "id": r["id"].split("#")[0],
                "lot": r["id"].split("#")[1] if "#" in r["id"] else None,
                "date": r["date"],
                "buyer": r["buyer"],
                "bidders": len(r["tenderers"]),
                "value_sek": r["value"],
                "won": r["winner"] == firm,
                "url": ted_url(r["id"]),
            }
            for r in recent
        ],
    }


def brief_md(a: dict) -> str:
    ls = a["long_shots"]
    loss = a["expected_loss_sek"]
    org = f"org. nr {a['org_id']} · " if a["org_id"] else ""
    lines = [
        f"# {a['name']}",
        "",
        f"{org}{a['segment']} · public construction tenders above the EU threshold, {PERIOD}",
        "",
        f"**{a['name']} entered {a['bids']} tenders and won {a['wins']}.** "
        f"If every bidder had the same chance (1 in n) it would have won "
        f"{a['expected_wins']}.",
        "",
        f"**{ls['bids']} of those bids were long shots** "
        f"(six or more bidders, so a win chance of about 1 in 6 or less). "
        f"It won {ls['wins']} of them ({ls['expected_wins']} expected).",
        "",
        f"At a bid cost of 0.6% of contract value and a 3% margin, the long shots cost "
        f"about **{msek(loss['base'])} MSEK** more than the margin they could be expected "
        f"to bring. Under the optimistic and conservative assumptions the figure is "
        f"{msek(loss['optimistic'])} and {msek(loss['conservative'])} MSEK.",
        "",
        "## By number of bidders",
        "",
        "| Bidders | Bids | Wins | Expected at 1 in n |",
        "|---|---:|---:|---:|",
    ]
    for band, b in a["bands"].items():
        if b["bids"]:
            lines.append(f"| {band} | {b['bids']} | {b['wins']} | {b['expected']} |")
    lines += ["", "## Most frequent buyers", ""]
    for b in a["top_buyers"]:
        lines.append(f"- {b['buyer']}: {b['bids']} bids, {b['wins']} won")
    lines += ["", "## Most frequent competitors", ""]
    lines.append(", ".join(f"{c['name']} ({c['times']})" for c in a["competitors"]) + ".")
    lines += ["", "## Most recent long shots", ""]
    for e in a["recent_long_shots"]:
        value = f"{msek(e['value_sek'])} MSEK" if e["value_sek"] else "value not published"
        outcome = "won" if e["won"] else "lost"
        lot = f", lot {e['lot']}" if e["lot"] else ""
        when = f"{e['date']}, " if e["date"] else ""
        lines.append(
            f"- {when}{e['buyer']}: {e['bidders']} bidders, {value}, {outcome} "
            f"([notice {e['id']}{lot}]({e['url']}))"
        )
    lines += [
        "",
        "---",
        "",
        "Source: TED award notices; every bidder is published in Swedish notices. "
        "Below-threshold tenders are not in TED, so the costs are a lower bound. "
        f"Company status: {a['status']} in Bolagsverket's register of {a['status_date']}. "
        "Assumptions: "
        "[thresholds](../../model/thresholds.md). Method: "
        "[results](../../model/results.md).",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    records, firms = load(con)
    con.close()

    counts = Counter(f for r in records for f in r["tenderers"])
    accounts = [account(f, records, firms) for f, k in counts.items() if k >= MIN_BIDS]
    accounts.sort(key=lambda a: -a["expected_loss_sek"]["base"])
    habit = [a for a in accounts if a["long_shots"]["bids"] >= MIN_LONG_SHOTS]
    # Status gate: a company that is bankrupt, in reorganisation, in liquidation
    # or deregistered is never listed; it is reported apart.
    listed = [a for a in habit if a["status"] != "not active"]
    excluded = [
        {
            "name": a["name"],
            "org_id": a["org_id"],
            "reason": a["status_reason"],
            "since": a["status_since"],
            "long_shots": a["long_shots"]["bids"],
        }
        for a in habit
        if a["status"] == "not active"
    ]
    regional = [a for a in listed if a["segment"] == "regional / mid-size"][:TOP_REGIONAL]
    groups = [a for a in listed if a["segment"] == "national group"][:TOP_GROUPS]

    all_bids = sum(len(r["tenderers"]) for r in records)
    ls_records = [r for r in records if D.BASE.is_long_shot(len(r["tenderers"]))]
    market = {
        "period": PERIOD,
        "tenders": len(records),
        "bids": all_bids,
        "firms": len(counts),
        "long_shot_tenders": len(ls_records),
        "long_shot_bids": sum(len(r["tenderers"]) for r in ls_records),
        "expected_loss_sek": {
            s.name: round(
                sum(
                    s.expected_loss(len(r["tenderers"]), r["value"]) * len(r["tenderers"])
                    for r in records
                )
            )
            for s in D.SCENARIOS
        },
        "firms_with_min_bids": len(accounts),
    }
    scatter = [
        {"name": a["name"], "bids": a["bids"], "wins": a["wins"], "expected": a["expected_wins"]}
        for a in accounts
        if a["bids"] >= 20
    ]
    payload = {
        "market": market,
        "scenarios": {
            s.name: {"c": s.c, "m": s.m, "threshold": s.threshold, "min_bidders": s.min_bidders()}
            for s in D.SCENARIOS
        },
        "regional": regional,
        "groups": groups,
        "wins_vs_expected": scatter,
        "excluded_not_active": excluded,
        "status_date": next(iter(firms.values())).get("file_date"),
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "accounts.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    for old in BRIEFS.glob("*.md"):
        old.unlink()
    BRIEFS.mkdir(parents=True, exist_ok=True)
    for a in regional + groups:
        (BRIEFS / f"{a['slug']}.md").write_text(brief_md(a), encoding="utf-8")
    print(json.dumps(market, indent=2))
    print(
        "top regional:", [(a["name"], msek(a["expected_loss_sek"]["base"])) for a in regional[:8]]
    )
    print("groups:", [(a["name"], msek(a["expected_loss_sek"]["base"])) for a in groups])


if __name__ == "__main__":
    main()
