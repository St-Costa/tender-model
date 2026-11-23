"""Recover usable lots from multi-lot Swedish notices via eForms XML.

For each multi-lot SWE notice in data/raw/: fetch XML (cached in
data/raw/xml/), parse per-lot bidder sets, assign the winner ONLY on
unambiguous normalized-name match with the API winner array, apply the
usable filter per lot (>=2 tenderers, winner among them), insert as
{pub}#{lot} into DuckDB.

Usage:
    uv run python scripts/recover_multilot.py --limit 20   # pilot
    uv run python scripts/recover_multilot.py              # full run
    uv run python scripts/recover_multilot.py --skip-download
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from tender_model import db as store
from tender_model import multilot as ml
from tender_model import ted_api as api
from tender_model import tenders as T

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
XML = RAW / "xml"
DB = ROOT / "data" / "ted.duckdb"


def multi_notices() -> list[dict]:
    out = []
    for year in [2023, 2024, 2025, 2026]:
        p = RAW / f"SWE-awards-{year}.json"
        if p.exists():
            out.extend(json.loads(p.read_text()))
    seen, uniq = set(), []
    for n in out:
        pub = n.get("publication-number")
        if pub and pub not in seen:
            seen.add(pub)
            uniq.append(n)
    res = []
    for n in uniq:
        lots = n.get("result-lot-identifier")
        lots = lots if isinstance(lots, list) else ([lots] if lots else [])
        if len(set(map(str, lots))) > 1:
            res.append(n)
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--skip-download", action="store_true")
    args = ap.parse_args()
    XML.mkdir(parents=True, exist_ok=True)
    notices = multi_notices()
    if args.limit:
        notices = notices[: args.limit]
    print(f"multi-lot notices: {len(notices)}")
    stats = {"lots": 0, "usable": 0, "ambiguous_winner": 0, "single": 0, "xml_fail": 0}
    recovered = []
    for n in notices:
        pub = n.get("publication-number")
        xp = XML / f"{pub}.xml"
        if not xp.exists() and not args.skip_download:
            try:
                xp.write_bytes(ml.fetch_xml(pub))
            except Exception as e:  # noqa: BLE001 - network, counted
                print(f"{pub}: download failed ({e})")
                stats["xml_fail"] += 1
                continue
            time.sleep(1.5)
        if not xp.exists():
            stats["xml_fail"] += 1
            continue
        try:
            orgs, ts = ml.parse_lots(xp.read_bytes())
        except Exception as e:  # noqa: BLE001 - malformed XML, counted
            print(f"{pub}: parse failed ({e})")
            stats["xml_fail"] += 1
            continue
        winners = {T.normalize_name(w) for w in api.vals(n, "winner-name") if w}
        winner_orgs = {ml.norm_org(w) for w in api.vals(n, "winner-identifier") if w}
        winner_orgs.discard(None)
        by_lot: dict[str, list] = {}
        for t in ts:
            org = orgs.get(t["org_id"] or "")
            if t["lot_id"] and org and org.get("name"):
                by_lot.setdefault(t["lot_id"], []).append(org)
        for lot, bidders in by_lot.items():
            names = sorted({T.normalize_name(b["name"]) for b in bidders})
            if len(names) < 2:
                stats["single"] += 1
                continue
            lot_orgs = {ml.norm_org(b.get("company_id")) for b in bidders}
            lot_orgs.discard(None)
            # Org-number match first (exact), name match as fallback.
            org_hit = winner_orgs & lot_orgs
            hit = set()
            if len(org_hit) == 1:
                oid = next(iter(org_hit))
                hit = {
                    T.normalize_name(b["name"])
                    for b in bidders
                    if ml.norm_org(b.get("company_id")) == oid
                }
            if not hit:
                hit = winners & set(names)
            if len(hit) != 1:
                stats["ambiguous_winner"] += 1
                continue
            stats["lots"] += 1
            org = {T.normalize_name(b["name"]): (b.get("company_id") or None) for b in bidders}
            tender = {
                "publication_number": f"{pub}#{lot}",
                "tenderers": names,
                "winner": next(iter(hit)),
                "n_bidders": len(names),
                "value": T.contract_value(n),
                "buyer": (api.vals(n, "buyer-name") or [None])[0],
                "cpv": (api.vals(n, "classification-cpv") or [None])[0],
                "criterion": (api.vals(n, "award-criterion-type-lot") or [None])[0],
                "nuts": (api.vals(n, "place-of-performance") or [None])[0],
                "decision_date": (api.vals(n, "winner-decision-date") or [None])[0],
            }
            recovered.append((tender, org))
    if not args.skip_download or recovered:
        con = store.connect(DB)
        for tender, org in recovered:
            if tender["winner"] in tender["tenderers"] and len(tender["tenderers"]) >= 2:
                store.insert_tender(con, tender, org_ids=org)
                stats["usable"] += 1
        con.close()
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
