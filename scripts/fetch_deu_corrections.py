"""German construction contract notices, originals and their corrections.

A correction during the tender is published as a new version of the
contract notice (same notice type, same procedure identifier) carrying a
change reason code and, often, a description. Downloading every version
gives both the corrections and the denominator (tenders per buyer).
Sequential, 1.5 s pause; existing files are kept.

Usage: uv run python scripts/fetch_deu_corrections.py
Writes data/raw/DEU-cn-{2025,2026}.json (2026 runs to today).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from tender_model import ted_api as api

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

RANGES = {
    "DEU-cn-2025.json": ("20250101", "20251231"),
    "DEU-cn-2026.json": ("20260101", date.today().strftime("%Y%m%d")),
}


def main() -> None:
    for fname, (date_from, date_to) in RANGES.items():
        dest = RAW / fname
        if dest.exists():
            print(f"{dest} exists, skip")
            continue
        q = api.build_cn_query("DEU", date_from, date_to)
        n = api.fetch_notices(q, dest, max_results=60000, fields=api.CN_FIELDS)
        print(f"wrote {dest} ({n} notices)")


if __name__ == "__main__":
    main()
