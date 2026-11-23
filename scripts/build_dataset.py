"""Download TED award/modification notices and build the DuckDB dataset.

Usage:
    uv run python scripts/build_dataset.py --all
    uv run python scripts/build_dataset.py --skip-download   # rebuild DB from data/raw/

Raw JSON is cached under data/raw/ (never re-downloaded). Derived tables go
to data/ted.duckdb (gitignored, regenerable). See docs/data/pipeline.md.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tender_model import db as store
from tender_model import ted_api as api
from tender_model import tenders as T

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "ted.duckdb"

SE_YEARS = [2023, 2024, 2025, 2026]
EU_2025 = ["BEL", "NLD", "POL", "ESP", "FRA", "DEU"]  # SWE covered by SE files
EU_SWE_FILE = "SWE-awards-2025"  # reused for the Europe corpus, no second download
MODIF_2025 = [("DEU", "20250101", "20251231")]


def raw_name(prefix: str) -> Path:
    return RAW / f"{prefix}.json"


def download_all(max_results: int = 26000) -> dict[str, int]:
    """Download all Day-1 corpora. Returns {name: n_notices}."""
    RAW.mkdir(parents=True, exist_ok=True)
    summary: dict[str, int] = {}
    for year in SE_YEARS:
        date_from, date_to = f"{year}0101", f"{year}1231"
        if year == 2026:
            date_to = "20261123"  # frozen at feasibility-check date
        q = api.build_award_query("SWE", date_from, date_to)
        name = f"SWE-awards-{year}"
        n = api.fetch_notices(q, raw_name(name), max_results=max_results)
        summary[name] = n
        print(f"{name}: {n}")
    for country in EU_2025:
        q = api.build_award_query(country, "20250101", "20251231")
        name = f"{country}-awards-2025"
        n = api.fetch_notices(q, raw_name(name), max_results=max_results)
        summary[name] = n
        print(f"{name}: {n}")
    for country, date_from, date_to in MODIF_2025:
        q = api.build_modif_query(country, date_from, date_to)
        name = f"{country}-modif-2025"
        n = api.fetch_notices(q, raw_name(name), max_results=max_results)
        summary[name] = n
        print(f"{name}: {n}")
    (RAW / "download_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def _fnum(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v > 1.0 else None


def europe_row(notice: dict, country: str) -> dict:
    vals = api.vals
    lows = [_fnum(x) for x in vals(notice, "tender-value-lowest")]
    highs = [_fnum(x) for x in vals(notice, "tender-value-highest")]
    ests = [_fnum(x) for x in vals(notice, "estimated-value-lot")]
    ests += [_fnum(x) for x in vals(notice, "estimated-value-proc")]
    wins = [_fnum(x) for x in vals(notice, "tender-value")]
    return {
        "publication_number": (vals(notice, "publication-number") or [None])[0],
        "country": country,
        "n_bidders": T.tender_count(notice),
        "lowest": next((v for v in lows if v is not None), None),
        "highest": next((v for v in highs if v is not None), None),
        "estimate": next((v for v in ests if v is not None), None),
        "winner_value": next((v for v in wins if v is not None), None),
    }


def build_db() -> dict:
    """Build DuckDB from cached raw files. Returns counts and filter stats."""
    con = store.connect(DB_PATH)
    con.execute(
        """CREATE TABLE IF NOT EXISTS europe (
               publication_number VARCHAR, country VARCHAR, n_bidders INTEGER,
               lowest DOUBLE, highest DOUBLE, estimate DOUBLE, winner_value DOUBLE)"""
    )
    con.execute("DELETE FROM tenders")
    con.execute("DELETE FROM bids")
    con.execute("DELETE FROM europe")

    stats: dict[str, int] = {"raw": 0, "usable": 0, "europe": 0}
    reasons: dict[str, int] = {}

    # Swedish bid-win corpus: all SE award years.
    for year in SE_YEARS:
        path = raw_name(f"SWE-awards-{year}")
        if not path.exists():
            continue
        for notice in api.load_raw(path):
            stats["raw"] += 1
            reason = T.usable_reason(notice)
            if reason is not None:
                reasons[reason] = reasons.get(reason, 0) + 1
                continue
            tender = T.parse_usable(notice)
            names = api.vals(notice, "organisation-name-tenderer")
            ids = api.vals(notice, "organisation-identifier-tenderer")
            padded = ids + [None] * len(names)
            org = {T.normalize_name(n): (i or None) for n, i in zip(names, padded, strict=False)}
            store.insert_tender(con, tender, org_ids=org)
            stats["usable"] += 1

    # Europe dispersion corpus: 2025 awards for 7 countries
    # (SWE rows come from the SE file above, not a second download).
    for country in EU_2025 + ["SWE"]:
        path = raw_name(f"{country}-awards-2025" if country != "SWE" else EU_SWE_FILE)
        if not path.exists():
            continue
        for notice in api.load_raw(path):
            row = europe_row(notice, country)
            if row["n_bidders"] and (row["lowest"] or row["highest"] or row["estimate"]):
                con.execute(
                    "INSERT INTO europe VALUES (?, ?, ?, ?, ?, ?, ?)",
                    [
                        row["publication_number"],
                        row["country"],
                        row["n_bidders"],
                        row["lowest"],
                        row["highest"],
                        row["estimate"],
                        row["winner_value"],
                    ],
                )
                stats["europe"] += 1

    con.execute("VACUUM")
    counts = store.tender_counts(con)
    con.close()
    summary = {"counts": counts, "stats": stats, "reasons": reasons}
    (RAW / "build_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    return summary


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--all", action="store_true", help="download then build")
    p.add_argument("--skip-download", action="store_true", help="build DB from cached raw")
    p.add_argument("--download-only", action="store_true", help="download without building")
    args = p.parse_args()
    if args.skip_download:
        build_db()
    elif args.download_only:
        download_all()
    elif args.all:
        download_all()
        build_db()
    else:
        p.print_help()


if __name__ == "__main__":
    main()
