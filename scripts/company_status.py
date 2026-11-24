"""Check every company in the data against Bolagsverket's bulk file.

Input: data/raw/registry/bolagsverket_bulkfil.zip, downloaded by hand from
Bolagsverket's high-value datasets page (free, no registration; see
docs/data/company-status.md). The file date is the status date.

Writes table company_status in data/ted.duckdb, one row per organisation
number: active or not, reason, since when. Companies without an organisation
number, or not found in the file, are "unknown".

Usage:
    uv run python scripts/company_status.py
"""

from __future__ import annotations

import datetime as dt
import json
import zipfile
from pathlib import Path

import duckdb

from tender_model import company_status as CS

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
ZIP = ROOT / "data" / "raw" / "registry" / "bolagsverket_bulkfil.zip"


def main() -> None:
    if not ZIP.exists():
        raise SystemExit(f"missing {ZIP.relative_to(ROOT)}: see docs/data/company-status.md")
    with zipfile.ZipFile(ZIP) as zf:
        info = next(i for i in zf.infolist() if i.filename.endswith(".txt"))
        file_date = dt.date(*info.date_time[:3]).isoformat()

    con = duckdb.connect(str(DB))
    firms = con.execute("SELECT firm, org_id FROM firms").fetchall()
    swedish = {o for _, o in firms if o and len(o) == 11 and o[6] == "-"}
    found = CS.lookup(ZIP, swedish)

    con.execute(
        """CREATE OR REPLACE TABLE company_status (
               firm VARCHAR, org_id VARCHAR, status VARCHAR, reason VARCHAR,
               since VARCHAR, registry_name VARCHAR, file_date VARCHAR)"""
    )
    rows = []
    for firm, org in firms:
        s = found.get(org) if org else None
        if s is None:
            rows.append((firm, org, "unknown", "", None, None, file_date))
        else:
            status = "active" if s.active else "not active"
            rows.append((firm, org, status, s.reason, s.since, s.name, file_date))
    con.executemany("INSERT INTO company_status VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
    counts = dict(
        con.execute("SELECT status, COUNT(*) FROM company_status GROUP BY status").fetchall()
    )
    con.close()
    print(json.dumps({"file_date": file_date, "firms": len(firms), "by_status": counts}))


if __name__ == "__main__":
    main()
