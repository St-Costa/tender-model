"""Download the eForms XML of multi-lot Swedish award notices.

The per-lot bidder sets of multi-lot notices are only in the full XML. This
script fills the cache in data/raw/xml/ (sequential, 1.5 s pause); the lots
are recovered when the database is built (`scripts/build_dataset.py`, see
`tender_model.multilot.recover_notice`).

Usage:
    uv run python scripts/recover_multilot.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from tender_model import multilot as ml

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
XML = RAW / "xml"
SE_YEARS = [2023, 2024, 2025, 2026]


def main() -> None:
    XML.mkdir(parents=True, exist_ok=True)
    fetched, cached, failed = 0, 0, 0
    for year in SE_YEARS:
        path = RAW / f"SWE-awards-{year}.json"
        if not path.exists():
            continue
        for notice in json.loads(path.read_text()):
            pub = notice.get("publication-number")
            if not pub or not ml.is_multi_lot(notice):
                continue
            target = XML / f"{pub}.xml"
            if target.exists():
                cached += 1
                continue
            try:
                target.write_bytes(ml.fetch_xml(pub))
                fetched += 1
            except Exception as e:  # noqa: BLE001 - network errors are counted, not fatal
                print(f"{pub}: download failed ({e})")
                failed += 1
            time.sleep(1.5)
    print(json.dumps({"fetched": fetched, "cached": cached, "failed": failed}))


if __name__ == "__main__":
    main()
