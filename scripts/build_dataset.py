"""Download TED award/modification notices and build the DuckDB dataset.

Usage:
    uv run python scripts/build_dataset.py --all            # download + build
    uv run python scripts/build_dataset.py --skip-download  # rebuild DB from data/raw/

Raw JSON is cached under data/raw/ and the XML of multi-lot notices under
data/raw/xml/ (filled by scripts/recover_multilot.py); nothing is downloaded
twice. Derived tables go to data/ted.duckdb (gitignored, regenerable). See
docs/data/pipeline.md.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tender_model import db as store
from tender_model import multilot as ml
from tender_model import ted_api as api
from tender_model import tenders as T

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "ted.duckdb"
XML = RAW / "xml"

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


def notice_row(notice: dict) -> dict:
    """One Swedish award notice for the crowding model: ex-ante fields + count."""
    vals = api.vals
    crits = [c for c in vals(notice, "award-criterion-type-lot") if c]
    pub = (vals(notice, "publication-number") or [None])[0]
    return {
        "publication_number": pub,
        "year": int(T.notice_year(pub)) if pub else None,
        "n_tenders": T.tender_count(notice),
        "single_lot": T.is_single_lot(notice),
        "estimate": T.estimated_value(notice),
        "price_only": bool(crits) and all(c == "price" for c in crits),
        "procedure": (vals(notice, "procedure-type") or [None])[0],
        "framework": T.is_framework(notice),
        "nuts": (vals(notice, "place-of-performance") or [None])[0],
        "cpv": (vals(notice, "classification-cpv") or [None])[0],
        "buyer": (vals(notice, "buyer-name") or [None])[0],
    }


NOTICE_COLUMNS = [
    "publication_number",
    "year",
    "n_tenders",
    "single_lot",
    "estimate",
    "price_only",
    "procedure",
    "framework",
    "nuts",
    "cpv",
    "buyer",
]


def swedish_notices() -> list[dict]:
    """All cached Swedish award notices, each publication number once."""
    seen: set[str] = set()
    out = []
    for year in SE_YEARS:
        path = raw_name(f"SWE-awards-{year}")
        if not path.exists():
            continue
        for notice in api.load_raw(path):
            pub = (api.vals(notice, "publication-number") or [None])[0]
            if pub and pub not in seen:
                seen.add(pub)
                out.append(notice)
    return out


def build_db() -> dict:
    """Build DuckDB from cached raw files. Returns counts and filter stats."""
    con = store.connect(DB_PATH)
    con.execute(
        """CREATE TABLE IF NOT EXISTS europe (
               publication_number VARCHAR, country VARCHAR, n_bidders INTEGER,
               lowest DOUBLE, highest DOUBLE, estimate DOUBLE, winner_value DOUBLE)"""
    )
    con.execute(
        """CREATE OR REPLACE TABLE notices_se (
               publication_number VARCHAR, year INTEGER, n_tenders INTEGER,
               single_lot BOOLEAN, estimate DOUBLE, price_only BOOLEAN,
               procedure VARCHAR, framework BOOLEAN, nuts VARCHAR, cpv VARCHAR,
               buyer VARCHAR)"""
    )
    for table in ("tenders", "bids", "firms", "europe"):
        con.execute(f"DELETE FROM {table}")

    stats: dict[str, int] = {"raw": 0, "usable_single_lot": 0, "europe": 0}
    reasons: dict[str, int] = {}
    multilot: dict[str, int] = {"notices": 0, "lots": 0, "xml_missing": 0}

    # Swedish bid-win corpus: single-lot notices from the API fields,
    # multi-lot notices from the cached eForms XML.
    notices = swedish_notices()
    con.executemany(
        f"INSERT INTO notices_se VALUES ({', '.join('?' * len(NOTICE_COLUMNS))})",
        [[r[c] for c in NOTICE_COLUMNS] for r in map(notice_row, notices)],
    )
    for notice in notices:
        stats["raw"] += 1
        if ml.is_multi_lot(notice):
            multilot["notices"] += 1
            pub = api.vals(notice, "publication-number")[0]
            xml_path = XML / f"{pub}.xml"
            if not xml_path.exists():
                multilot["xml_missing"] += 1
                continue
            for lot in ml.recover_notice(notice, xml_path.read_bytes(), multilot):
                store.insert_tender(
                    con, lot, org_ids=lot.pop("org_ids"), raw_names=lot.pop("raw_names")
                )
            continue
        reason = T.usable_reason(notice)
        if reason is not None:
            reasons[reason] = reasons.get(reason, 0) + 1
            continue
        tender = T.parse_usable(notice)
        org_ids, raw_names = T.tenderer_records(notice)
        store.insert_tender(con, tender, org_ids=org_ids, raw_names=raw_names)
        stats["usable_single_lot"] += 1

    identity = store.resolve_firms(con)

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
    by_year = dict(
        con.execute(
            "SELECT split_part(split_part(publication_number, '#', 1), '-', 2) AS y, COUNT(*)"
            " FROM tenders GROUP BY y ORDER BY y"
        ).fetchall()
    )
    con.close()
    summary = {
        "counts": counts,
        "usable_by_year": by_year,
        "stats": stats,
        "single_lot_rejections": reasons,
        "multi_lot": multilot,
        "identity": identity,
    }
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
