"""Step 8 extension: download all German construction awards of 2024.

Mirrors the DEU-awards-2025.json corpus (search API, sequential, 1.5 s
pause) so the denominator can cover 2022-2025 instead of 2022-2023.
Usage: uv run python scripts/fetch_deu_2024.py
Writes data/raw/DEU-awards-2024.json.
"""

from __future__ import annotations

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


def main() -> None:
    dest = RAW / "DEU-awards-2024.json"
    if dest.exists():
        print(f"{dest} exists, skip")
        return
    q = api.build_award_query("DEU", "20240101", "20241231")
    n = api.fetch_notices(q, dest, max_results=30000, fields=FIELDS)
    print(f"wrote {dest} ({n} notices)")


if __name__ == "__main__":
    main()
