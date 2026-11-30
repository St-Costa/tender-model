"""Weekly signal: this week's Swedish construction tenders, and how crowded they will be.

Downloads the competition notices published the week before the calling week
(Monday to Sunday), and for each single-lot tender predicts, with the crowding model that passed its
pre-registered test (docs/model/preregistration.md, Test 1):

- the expected number of bidders and the chance of six or more;
- the ex-ante chance of winning, E[1/n], since winning is close to 1/n once
  the bidders are known (docs/model/results.md).

Next to each tender it lists the firms that bid most often for that buyer,
and for that kind of work in that region (counts from 2024 to 23 Nov 2026).
These lists are history, not predictions.

Every run is also saved under docs/output/forecasts/ with the procedure
identifier, so the forecasts can be scored when the awards are published.

Usage:
    uv run python scripts/weekly_signal.py [--to YYYY-MM-DD]
Writes docs/output/weekly_signal.json, weekly_signal.md and
docs/output/forecasts/<date>.json.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
from collections import Counter
from pathlib import Path

import duckdb
import numpy as np

from tender_model import crowding as C
from tender_model import db as store
from tender_model import ted_api as api

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
RAW = ROOT / "data" / "raw"
OUT_DIR = ROOT / "docs" / "output"
FORECASTS = OUT_DIR / "forecasts"

CN_QUERY = (
    "classification-cpv=45* AND notice-type=cn-standard AND buyer-country=SWE"
    " AND publication-date>={date_from} AND publication-date<={date_to}"
)
CN_FIELDS = [
    "publication-number",
    "publication-date",
    "procedure-identifier",
    "title-proc",
    "buyer-name",
    "classification-cpv",
    "estimated-value-lot",
    "estimated-value-proc",
    "award-criterion-type-lot",
    "procedure-type",
    "framework-agreement-lot",
    "place-of-performance",
    "identifier-lot",
    "deadline-receipt-tender-date-lot",
]
NUTS2 = {
    "SE11": "Stockholm",
    "SE12": "East Middle Sweden",
    "SE21": "Småland and islands",
    "SE22": "South Sweden",
    "SE23": "West Sweden",
    "SE31": "North Middle Sweden",
    "SE32": "Middle Norrland",
    "SE33": "Upper Norrland",
    "SWE": "Sweden (no region given)",
}
WORK_TYPE = {
    "buildings": "buildings",
    "engineering": "engineering structures",
    "roads_rail": "roads and rail",
    "installation": "installation",
    "other": "other construction",
}


def swedish_text(notice: dict, key: str) -> str | None:
    v = notice.get(key)
    if isinstance(v, dict):
        texts = v.get("swe") or v.get("eng") or next(iter(v.values()), [])
        text = " ".join(texts) if isinstance(texts, list) else str(texts)
        return html.unescape(" ".join(text.split()))
    return None


def first(notice: dict, key: str):
    return (api.vals(notice, key) or [None])[0]


def tender_row(notice: dict) -> dict:
    crits = [c for c in api.vals(notice, "award-criterion-type-lot") if c]
    est = None
    for key in ("estimated-value-lot", "estimated-value-proc"):
        for raw in api.vals(notice, key):
            try:
                v = float(raw)
            except (TypeError, ValueError):
                continue
            if v > 1.0 and est is None:
                est = v
    pub = first(notice, "publication-number")
    return {
        "id": pub,
        "procedure_id": first(notice, "procedure-identifier"),
        "url": f"https://ted.europa.eu/en/notice/-/detail/{pub}",
        "title": swedish_text(notice, "title-proc"),
        "buyer": store.clean_display(first(notice, "buyer-name") or ""),
        "published": (first(notice, "publication-date") or "")[:10],
        "deadline": (first(notice, "deadline-receipt-tender-date-lot") or "")[:10] or None,
        "estimate": est,
        "price_only": bool(crits) and all(c == "price" for c in crits),
        "procedure": first(notice, "procedure-type"),
        "framework": any(x != "none" for x in api.vals(notice, "framework-agreement-lot")),
        "nuts": first(notice, "place-of-performance"),
        "cpv": first(notice, "classification-cpv"),
        "lots": len(set(api.vals(notice, "identifier-lot"))),
    }


def history(con) -> tuple[dict, dict, dict]:
    """Bid counts by (buyer) and by (work type, NUTS2), plus display names."""
    names = dict(con.execute("SELECT firm, display_name FROM firms").fetchall())
    rows = con.execute(
        "SELECT b.firm, t.buyer, t.cpv, t.nuts FROM bids b"
        " JOIN tenders t ON t.publication_number = b.tender_id"
    ).fetchall()
    by_buyer: dict[str, Counter] = {}
    by_cell: dict[tuple, Counter] = {}
    for firm, buyer, cpv, nuts in rows:
        if buyer:
            by_buyer.setdefault(store.clean_display(buyer).lower(), Counter())[firm] += 1
        by_cell.setdefault((C.cpv_group(cpv), (nuts or "")[:4]), Counter())[firm] += 1
    return by_buyer, by_cell, names


def fit_crowding(con) -> C.NBModel:
    """Production fit: every single-lot notice with a tender count, 2024 to freeze."""
    cols = ["estimate", "price_only", "procedure", "framework", "nuts", "cpv", "n_tenders"]
    rows = con.execute(
        f"SELECT {', '.join(cols)} FROM notices_se"
        " WHERE single_lot AND n_tenders >= 1 AND year >= 2024"
    ).fetchall()
    notices = [dict(zip(cols, r, strict=True)) for r in rows]
    med = C.median_log_estimate(notices)
    X = np.array([C.design_row(n, med) for n in notices])
    y = np.array([float(n["n_tenders"]) for n in notices])
    return C.fit_nb(X, y, med)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--week",
        type=dt.date.fromisoformat,
        default=dt.date.today(),
        help="any day of the calling week (Monday to Sunday); default today",
    )
    args = ap.parse_args()
    # The list is for a calling week, Monday to Sunday. Its tenders are the ones
    # published the full week before (Monday to Sunday), open for bids now.
    monday = args.week - dt.timedelta(days=args.week.weekday())
    date_from = monday - dt.timedelta(days=7)
    date_to = monday - dt.timedelta(days=1)

    raw_path = RAW / f"SWE-cn-{date_from:%Y%m%d}-{date_to:%Y%m%d}.json"
    if not raw_path.exists():
        query = CN_QUERY.format(date_from=f"{date_from:%Y%m%d}", date_to=f"{date_to:%Y%m%d}")
        api.fetch_notices(query, raw_path, max_results=2000, fields=CN_FIELDS)
    notices = [tender_row(n) for n in api.load_raw(raw_path)]
    # The search matches any CPV 45 code, including secondary ones; keep tenders
    # whose main CPV is construction work.
    works = [n for n in notices if (n["cpv"] or "").startswith("45")]
    single = [n for n in works if n["lots"] <= 1]

    con = duckdb.connect(str(DB), read_only=True)
    model = fit_crowding(con)
    by_buyer, by_cell, names = history(con)
    con.close()

    X = np.array([C.design_row(n, model.median_log_estimate) for n in single])
    expected = model.mean(X) if len(single) else np.array([])
    p_six = model.prob_at_least(X, 6) if len(single) else np.array([])
    win = model.expected_inverse(X) if len(single) else np.array([])

    tenders = []
    for n, mu, p6, w in zip(single, expected, p_six, win, strict=True):
        group = C.cpv_group(n["cpv"])
        nuts2 = (n["nuts"] or "")[:4]
        buyer_hist = by_buyer.get(n["buyer"].lower(), Counter()).most_common(3)
        cell_hist = by_cell.get((group, nuts2), Counter()).most_common(3)
        tenders.append(
            n
            | {
                "work_type": WORK_TYPE[group],
                "region": NUTS2.get(nuts2, nuts2 or "not stated"),
                "expected_bidders": round(float(mu), 1),
                "p_six_or_more": round(float(p6), 2),
                "win_chance": round(float(w), 2),
                "frequent_bidders_buyer": [
                    {"name": names.get(f, f), "bids": k} for f, k in buyer_hist
                ],
                "frequent_bidders_region": [
                    {"name": names.get(f, f), "bids": k} for f, k in cell_hist
                ],
            }
        )
    tenders.sort(key=lambda t: -t["expected_bidders"])

    payload = {
        "week": [monday.isoformat(), (monday + dt.timedelta(days=6)).isoformat()],
        "from": date_from.isoformat(),
        "to": date_to.isoformat(),
        "published": len(notices),
        "main_cpv_construction": len(works),
        "single_lot": len(single),
        "multi_lot_skipped": len(works) - len(single),
        "model": {
            "spec": "docs/model/preregistration.md (Test 1, passed)",
            "fit": "single-lot Swedish award notices, 2024 to 23 Nov 2026",
            "alpha": model.alpha,
            "coefficients": dict(zip(model.features, map(float, model.beta), strict=True)),
        },
        "tenders": tenders,
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "weekly_signal.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    FORECASTS.mkdir(parents=True, exist_ok=True)
    registry = {
        "made_on": monday.isoformat(),
        "window": [date_from.isoformat(), date_to.isoformat()],
        "forecasts": [
            {
                "notice": t["id"],
                "procedure_id": t["procedure_id"],
                "expected_bidders": t["expected_bidders"],
                "p_six_or_more": t["p_six_or_more"],
            }
            for t in tenders
        ],
    }
    (FORECASTS / f"{monday.isoformat()}.json").write_text(json.dumps(registry, indent=2))
    (OUT_DIR / "weekly_signal.md").write_text(markdown(payload), encoding="utf-8")
    print(f"{len(tenders)} single-lot tenders, {payload['multi_lot_skipped']} multi-lot skipped")


def markdown(p: dict) -> str:
    lines = [
        f"# Weekly signal: week of {p['week'][0]} to {p['week'][1]}",
        "",
        f"{p['published']} Swedish tenders with a construction code were published on TED "
        f"the week before ({p['from']} to {p['to']}); {p['main_cpv_construction']} have "
        "construction as their main code, and "
        f"the {p['single_lot']} single-lot ones are forecast below "
        f"({p['multi_lot_skipped']} multi-lot tenders are skipped: the model is fitted on "
        "single-lot notices).",
        "",
        "Expected bidders and the chance of six or more come from the crowding model, which "
        "passed its pre-registered test ([preregistration](../model/preregistration.md)). "
        "Win chance is E[1/n]. Frequent bidders are history (2024 – Nov 2026), not forecasts.",
        "",
        "| Tender | Buyer | Deadline | Estimate (MSEK) | Expected bidders | P(6+) | Win chance |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for t in p["tenders"]:
        est = f"{t['estimate'] / 1e6:,.1f}" if t["estimate"] else "–"
        title = (t["title"] or t["id"]).replace("|", "/")
        lines.append(
            f"| [{title}]({t['url']}) | {t['buyer']} | {t['deadline'] or '–'} | {est} | "
            f"{t['expected_bidders']} | {t['p_six_or_more']:.0%} | {t['win_chance']:.0%} |"
        )
    lines += ["", "## Who usually bids", ""]
    for t in p["tenders"][:10]:
        title = t["title"] or t["id"]
        buyer = ", ".join(f"{b['name']} ({b['bids']})" for b in t["frequent_bidders_buyer"])
        cell = ", ".join(f"{b['name']} ({b['bids']})" for b in t["frequent_bidders_region"])
        lines.append(f"**{title}** ({t['buyer']}, {t['work_type']}, {t['region']})")
        lines.append("")
        lines.append(f"- For this buyer: {buyer or 'no earlier tender in the data'}")
        lines.append(f"- For {t['work_type']}, {t['region']}: {cell or 'no earlier tender'}")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
