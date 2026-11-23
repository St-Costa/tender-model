"""Change orders in Germany: who modifies construction contracts, and why.

Germany publishes contract modifications on TED (7,597 construction
modifications in 2025). Each carries the buyer's declared justification and
a link to the original award. This script counts them by cause and by
buyer, and reports how many can be linked to a 2025 award (most originals
are older, outside the downloaded corpus).

Values are not reported: it is not verified whether the value field of a
modification notice is the change or the new contract total.

An appendix to the project, not a finished output: contractor-level figures
need the older awards to be downloaded first (docs/plan.md).

Usage:
    uv run python scripts/build_radar.py
Writes docs/output/radar.json.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from tender_model import radar as R
from tender_model import ted_api as api

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "output" / "radar.json"
TOP = 8


def main() -> None:
    mods = api.load_raw(RAW / "DEU-modif-2025.json")
    awards = {a.get("publication-number") for a in api.load_raw(RAW / "DEU-awards-2025.json")}

    by_cause: Counter = Counter()
    by_buyer: Counter = Counter()
    linked = 0
    for m in mods:
        cause, _ = R.cause_of([j for j in api.vals(m, "modification-justification") if j])
        by_cause[cause] += 1
        buyer = (api.vals(m, "buyer-name") or ["not stated"])[0]
        by_buyer[buyer] += 1
        if any(p in awards for p in R.prev_links(m.get("modification-previous-notice-identifier"))):
            linked += 1

    labels = {code[0]: code[1] for code in R.CAUSES.values()}
    payload = {
        "year": 2025,
        "modifications": len(mods),
        "linked_to_2025_award": linked,
        # Deutsche Bahn group companies publish as "DB <company> ...".
        "deutsche_bahn": sum(
            k for b, k in by_buyer.items() if b.startswith("DB ") or "Deutsche Bahn" in b
        ),
        "causes": [
            {"cause": c, "description": labels.get(c, "not stated"), "count": k}
            for c, k in by_cause.most_common()
        ],
        "top_buyers": [{"buyer": b, "count": k} for b, k in by_buyer.most_common(TOP)],
    }
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    print(json.dumps(payload, indent=2, ensure_ascii=False)[:1500])


if __name__ == "__main__":
    main()
