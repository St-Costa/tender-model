"""Bulk-download eForms award XML for usable tenders (BT weights, green flags).

Caches to data/raw/xml_awards/{pub}.xml. Sequential + 1.5 s pause, same
TED etiquette as the JSON client. Skips files already present.

Usage:
    uv run python scripts/fetch_award_xml.py [--limit N]
"""

from __future__ import annotations

import argparse
import time
import urllib.request
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "data" / "raw" / "xml_awards"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB), read_only=True)
    rows = con.execute("SELECT publication_number FROM tenders").fetchall()
    pubs = sorted({r[0].split("#")[0] for r in rows})
    con.close()
    if args.limit:
        pubs = pubs[: args.limit]
    missing = [p for p in pubs if not (OUT / f"{p}.xml").exists()]
    print(f"notices: {len(pubs)}, missing xml: {len(missing)}")
    for i, pub in enumerate(missing):
        try:
            req = urllib.request.Request(
                f"https://ted.europa.eu/en/notice/{pub}/xml",
                headers={"User-Agent": "tender-model/1.0"},
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                (OUT / f"{pub}.xml").write_bytes(resp.read())
        except Exception as e:  # noqa: BLE001 - counted, reported
            print(f"{pub}: failed ({e})")
        if (i + 1) % 50 == 0:
            print(f".. {i + 1}/{len(missing)}")
        time.sleep(1.5)
    print("done")


if __name__ == "__main__":
    main()
