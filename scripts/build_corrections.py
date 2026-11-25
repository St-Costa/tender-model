"""Corrections to German construction tenders → docs/output/corrections.json.

Reads data/raw/DEU-cn-*.json (scripts/fetch_deu_corrections.py) and the
change-order buyers of docs/output/change_orders.json, to ask whether the
buyers that change contracts after signing also correct tenders before it.
Rules in tender_model.corrections.

Usage: uv run python scripts/build_corrections.py
"""

from __future__ import annotations

import json
from pathlib import Path

from tender_model import ted_api as api
from tender_model.corrections import parse, summarize
from tender_model.de_buyers import buyer_key

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "output" / "corrections.json"
CHANGE_ORDERS = ROOT / "docs" / "output" / "change_orders.json"
FILES = ("DEU-cn-2025.json", "DEU-cn-2026.json")
SHOWN = 8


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
    OUT.write_text(json.dumps(s, indent=2, ensure_ascii=False))
    print(
        f"{s['tenders']} tenders, {s['tenders_corrected']} corrected "
        f"({s['share_corrected']:.1%}); DB {s['share_corrected_db']:.1%}, "
        f"other {s['share_corrected_other']:.1%}"
    )
    print(f"with text {s['with_text']}/{s['corrections']}: {s['topics']}")
    for b in s["buyers"]:
        print(f" {b['display'][:50]:50} {b['corrected']:4}/{b['tenders']:4} {b['share']:.1%}")
    for m in matched:
        print(
            f" CO {m['display'][:45]:45} change {m['change_rate']:.1%} "
            f"corrected {m['share_corrected']:.1%}"
        )


if __name__ == "__main__":
    main()
