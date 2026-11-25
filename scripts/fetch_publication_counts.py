"""How many construction awards and modifications Germany and Sweden publish.

Sweden publishes its awards but almost none of their changes: the reason
the change-order radar exists for Germany only. One count query per
country, year and kind; sequential, 1.5 s pause.

Usage: uv run python scripts/fetch_publication_counts.py (after
build_modification_share.py). Updates docs/output/change_orders.json.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from tender_model import ted_api as api

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "output" / "change_orders.json"

COUNTRIES = ("DEU", "SWE")


def main() -> None:
    payload = json.loads(OUT.read_text())
    ms = payload["modification_share"]
    years = ms["award_years"]
    counts: dict = {}
    for country in COUNTRIES:
        counts[country] = {"modifications": {}, "awards": {}}
        for y in years:
            for kind, build in (
                ("modifications", api.build_modif_query),
                ("awards", api.build_award_query),
            ):
                q = build(country, f"{y}0101", f"{y}1231")
                d = api._post({"query": q, "fields": ["publication-number"], "limit": 1})
                counts[country][kind][y] = d.get("totalNoticeCount")
                time.sleep(api.PAUSE_SECONDS)
    payload["published_by_country"] = counts
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    print(f"modifications per country: {counts}")


if __name__ == "__main__":
    main()
