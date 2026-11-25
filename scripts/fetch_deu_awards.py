"""Step 8 denominator: German construction awards from the search API.

The bulk packs give the old forms of 2022-2023; eForms notices (mandatory
from 25 October 2023) need the search API, which returns their winners.
Mirrors the DEU-awards-2025.json corpus (sequential, 1.5 s pause); existing
files are kept.
Usage: uv run python scripts/fetch_deu_awards.py
Writes data/raw/DEU-awards-*.json (2023q4 to the current year, which runs to today).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from tender_model import ted_api as api

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

FIELDS = [
    "publication-number",
    "buyer-country",
    "notice-type",
    "classification-cpv",
    "buyer-name",
    "winner-name",
    "winner-identifier",
    "tender-value",
    "received-submissions-type-code",
    "received-submissions-type-val",
]


RANGES = {
    "DEU-awards-2023q4.json": ("20231001", "20231231"),
    "DEU-awards-2024.json": ("20240101", "20241231"),
    "DEU-awards-2025.json": ("20250101", "20251231"),
    "DEU-awards-2026.json": ("20260101", date.today().strftime("%Y%m%d")),
}


# Contract dates of the recent awards (open contracts of the change-order
# leads): kept apart so the 2025 corpus, also used by the Europe analysis,
# is not re-downloaded with a different field list.
DATE_FIELDS = [
    "publication-number",
    "winner-decision-date",
    "contract-duration-start-date-lot",
    "contract-duration-end-date-lot",
]
DATE_RANGES = {
    "DEU-award-dates-2025.json": ("20250101", "20251231"),
    "DEU-award-dates-2026.json": ("20260101", date.today().strftime("%Y%m%d")),
}


def main() -> None:
    for fname, (date_from, date_to) in DATE_RANGES.items():
        dest = RAW / fname
        if not dest.exists():
            q = api.build_award_query("DEU", date_from, date_to)
            n = api.fetch_notices(q, dest, max_results=30000, fields=DATE_FIELDS)
            print(f"wrote {dest} ({n} notices)")
    for fname, (date_from, date_to) in RANGES.items():
        dest = RAW / fname
        if dest.exists():
            print(f"{dest} exists, skip")
            continue
        q = api.build_award_query("DEU", date_from, date_to)
        n = api.fetch_notices(q, dest, max_results=30000, fields=FIELDS)
        print(f"wrote {dest} ({n} notices)")


if __name__ == "__main__":
    main()
