"""German construction contract notices, their corrections, and the awards.

A correction during the tender is published as a new version of the
contract notice (same notice type, same procedure identifier) carrying a
change reason code and, often, a description. Downloading every version
gives both the corrections and the denominator (tenders per buyer).
Sequential, 1.5 s pause; existing files are kept.

Awards (with the procedure identifier) say who won a corrected tender; the
last 45 days of notices, with deadline and title, say which tenders are
open and were corrected recently.

Usage: uv run python scripts/fetch_deu_corrections.py
Writes data/raw/DEU-cn-{2025,2026}.json (2026 runs to today),
DEU-awards-proc-{2025,2026}.json and DEU-cn-open-{today}.json.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from tender_model import ted_api as api

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

RANGES = {
    "DEU-cn-2025.json": ("20250101", "20251231"),
    "DEU-cn-2026.json": ("20260101", date.today().strftime("%Y%m%d")),
}


TODAY = date.today()
OPEN_FILE = f"DEU-cn-open-{TODAY:%Y%m%d}.json"
OPEN_DAYS = 45


def fetch(dest: Path, query: str, fields: list[str]) -> None:
    if dest.exists():
        print(f"{dest} exists, skip")
        return
    n = api.fetch_notices(query, dest, max_results=60000, fields=fields)
    print(f"wrote {dest} ({n} notices)")


def main() -> None:
    for fname, (date_from, date_to) in RANGES.items():
        fetch(RAW / fname, api.build_cn_query("DEU", date_from, date_to), api.CN_FIELDS)
        award = fname.replace("DEU-cn-", "DEU-awards-proc-")
        q = api.build_award_query("DEU", date_from, date_to)
        fetch(RAW / award, q, api.AWARD_PROC_FIELDS)
    since = (TODAY - timedelta(days=OPEN_DAYS)).strftime("%Y%m%d")
    q = api.build_cn_query("DEU", since, TODAY.strftime("%Y%m%d"))
    fetch(RAW / OPEN_FILE, q, api.OPEN_FIELDS)


if __name__ == "__main__":
    main()
