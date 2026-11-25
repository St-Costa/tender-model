"""Corrections to German construction tenders → docs/output/corrections.json.

Reads data/raw/DEU-cn-*.json, DEU-awards-proc-*.json and the latest
DEU-cn-open-*.json (scripts/fetch_deu_corrections.py), and the change-order
buyers of docs/output/change_orders.json, to ask whether the buyers that
change contracts after signing also correct tenders before it. Leads: the
winners of corrected tenders, and open tenders corrected recently. Rules in
tender_model.corrections.

Usage: uv run python scripts/build_corrections.py
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from tender_model import ted_api as api
from tender_model.corrections import (
    RECENT_DAYS,
    correction_leads,
    parse,
    recent_open,
    summarize,
    tender_buyers,
)
from tender_model.de_buyers import buyer_key
from tender_model.de_identity import (
    company_key,
    is_placeholder_name,
    merge_unclassed,
    normalize_de_name,
)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "output" / "corrections.json"
CHANGE_ORDERS = ROOT / "docs" / "output" / "change_orders.json"
FILES = ("DEU-cn-2025.json", "DEU-cn-2026.json")
AWARD_FILES = ("DEU-awards-proc-2025.json", "DEU-awards-proc-2026.json")
SHOWN = 8
SHOWN_LEADS = 3  # leads of each class on the page, as in Part 3


def firm_key(name: str) -> str:
    n = normalize_de_name(name)
    return company_key(n["head"], n["form_class"])


def winners() -> tuple[dict[str, set[str]], dict[str, set[str]], dict[str, str]]:
    """Firm -> procedures won, firm -> buyer keys won from, firm -> display."""
    rows = []
    for f in AWARD_FILES:
        for a in api.load_raw(RAW / f):
            proc = (api.vals(a, "procedure-identifier") or [None])[0]
            buyer = buyer_key((api.vals(a, "buyer-name") or [""])[0])
            for w in set(api.vals(a, "winner-name")):
                if not is_placeholder_name(w):
                    rows.append((proc, buyer, w, firm_key(w)))
    merge = merge_unclassed({k for *_, k in rows})
    wins: dict[str, set[str]] = {}
    buyers: dict[str, set[str]] = {}
    spellings: dict[str, Counter] = {}
    for proc, buyer, name, k in rows:
        k = merge.get(k, k)
        if proc:
            wins.setdefault(k, set()).add(proc)
        buyers.setdefault(k, set()).add(buyer)
        spellings.setdefault(k, Counter())[name] += 1
    display = {k: c.most_common(1)[0][0] for k, c in spellings.items()}
    return wins, buyers, display


def leads(versions: list) -> dict:
    buyer_of, _ = tender_buyers(versions)
    doc_corrected = {v.procedure for v in versions if v.is_document_correction}
    open_file = sorted(RAW.glob("DEU-cn-open-*.json"))[-1]
    open_versions = [v for n in api.load_raw(open_file) if (v := parse(n))]
    as_of = max(v.date for v in open_versions)
    by_buyer = recent_open(open_versions, as_of)
    wins, buyers_won, display = winners()
    rows = correction_leads(wins, buyer_of, doc_corrected, buyers_won, by_buyer)
    for r in rows:
        r["display"] = display[r["key"]]
    n = len(rows) or 1
    return {
        "as_of": as_of,
        "recent_days": RECENT_DAYS,
        "classes": dict(Counter(r["class"] for r in rows)),
        "averages": {
            "won_corrected": round(sum(r["won_corrected"] for r in rows) / n, 2),
            "open_now": round(sum(r["open_now"] for r in rows) / n, 2),
        },
        "tenders_doc_corrected": len(doc_corrected & set(buyer_of)),
        # Share of all tenders with a document correction: a lead's share
        # of won tenders is read against it (a count favours big firms).
        "doc_share": round(len(doc_corrected & set(buyer_of)) / len(buyer_of), 4),
        "open_corrected": sum(len(t) for t in by_buyer.values()),
        "rows": [r for r in rows if r["class"] == "hot"][:SHOWN_LEADS]
        + [r for r in rows if r["class"] == "warm"][:SHOWN_LEADS],
    }


def main() -> None:
    versions = []
    for f in FILES:
        versions += [v for n in api.load_raw(RAW / f) if (v := parse(n))]
    s = summarize(versions)
    s["period"] = "2025–2026"

    # Buyers charted in the change-order section: their share of corrected
    # tenders, against all tenders. Matched on the same buyer key.
    co = json.loads(CHANGE_ORDERS.read_text())
    by_key = {b["buyer"]: b for b in summarize(versions, min_tenders=1)["buyers"]}
    matched = []
    for b in co["modification_share"]["leads"]["buyers"]:
        k = buyer_key(b["display"])
        if k in by_key and by_key[k]["tenders"] >= 10:
            c = by_key[k]
            matched.append(
                {
                    "display": b["display"],
                    "change_rate": b["rate"],
                    "tenders": c["tenders"],
                    "share_corrected": c["share"],
                }
            )
    s["change_order_buyers"] = matched
    s["change_order_buyers_charted"] = len(co["modification_share"]["leads"]["buyers"])
    s["buyers"] = s["buyers"][:SHOWN]
    s["leads"] = leads(versions)
    OUT.write_text(json.dumps(s, indent=2, ensure_ascii=False))
    print(
        f"{s['tenders']} tenders, {s['tenders_corrected']} corrected "
        f"({s['share_corrected']:.1%}); DB {s['share_corrected_db']:.1%}, "
        f"other {s['share_corrected_other']:.1%}"
    )
    print(f"with text {s['with_text']}/{s['corrections']}: {s['topics']}")
    for b in s["buyers"]:
        print(f" {b['display'][:50]:50} {b['corrected']:4}/{b['tenders']:4} {b['share']:.1%}")
    lv = s["leads"]
    print(f"leads {lv['classes']} avg {lv['averages']} open corrected {lv['open_corrected']}")
    for r in lv["rows"]:
        print(
            f" {r['class']:4} {r['display'][:45]:45} "
            f"{r['won_corrected']}/{r['won']} open {r['open_now']}"
        )
    for m in matched:
        print(
            f" CO {m['display'][:45]:45} change {m['change_rate']:.1%} "
            f"corrected {m['share_corrected']:.1%}"
        )


if __name__ == "__main__":
    main()
