"""German construction modification notices from the search API (eForms).

The search API carries the previous-notice link and the justification only
for eForms notices (from 25 October 2023). Older modifications (form F20)
are read from the monthly bulk packs instead (scripts/parse_f20.py).
Sequential, 1.5 s pause; existing files are kept.

Usage: uv run python scripts/fetch_deu_modifs.py
Writes data/raw/DEU-modif-*.json (2023q4 to the current year, which runs
to today).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from tender_model import ted_api as api

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

RANGES = {
    "DEU-modif-2023q4.json": ("20231025", "20231231"),
    "DEU-modif-2024.json": ("20240101", "20241231"),
    "DEU-modif-2025.json": ("20250101", "20251231"),
    "DEU-modif-2026.json": ("20260101", date.today().strftime("%Y%m%d")),
}


def main() -> None:
    for fname, (date_from, date_to) in RANGES.items():
        dest = RAW / fname
        if dest.exists():
            print(f"{dest} exists, skip")
            continue
        q = api.build_modif_query("DEU", date_from, date_to)
        n = api.fetch_notices(q, dest, max_results=30000)
        print(f"wrote {dest} ({n} notices)")


if __name__ == "__main__":
    main()
