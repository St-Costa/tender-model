"""Step 8: share of contracts modified, per contractor.

Denominator: German construction award notices of 2022-2025 won by a single
firm (F03/F06 notices from the bulk packs for 2022-2023, search-API
corpora for the eForms notices from late October 2023 on). Numerator: those
notices that a modification published in 2022-2025 links to. Each firm is
compared with the share expected from its own buyers. Rules in
tender_model.change_share.

Usage: uv run python scripts/build_modification_share.py
Updates docs/output/change_orders.json with "modification_share".
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from tender_model import ted_api as api
from tender_model.change_checks import check_share
from tender_model.change_leads import buyer_rates, contractor_leads, lead_averages
from tender_model.change_share import canon_pub, share_table, sole_winner
from tender_model.de_buyers import SAME_BUYER, buyer_group, buyer_key
from tender_model.de_corpora import AWARD_FILES, YEARS
from tender_model.de_identity import (
    company_key,
    is_placeholder_name,
    merge_unclassed,
    normalize_de_name,
)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "output" / "change_orders.json"

MIN_MATURE = 20  # a buyer is charted with at least this many mature contracts
SHOWN = 3  # leads of each class on the page
DATE_FILES = ("DEU-award-dates-2025.json", "DEU-award-dates-2026.json")


def first_day(notice: dict, key: str) -> str | None:
    """First date of a field, without time zone ("2026-11-13+01:00" -> "2026-11-13")."""
    v = (api.vals(notice, key) or [None])[0]
    return v[:10] if v else None


def contract_dates() -> dict[str, dict]:
    """Start, end and award decision of recent contracts (first lot's), by
    canonical publication number; dates without time zone."""
    out = {}
    for fname in DATE_FILES:
        if not (RAW / fname).exists():
            continue
        for a in api.load_raw(RAW / fname):
            pub = canon_pub(a.get("publication-number"))
            if not pub:
                continue
            out[pub] = {
                "start": first_day(a, "contract-duration-start-date-lot"),
                "end": first_day(a, "contract-duration-end-date-lot"),
                "decided": first_day(a, "winner-decision-date"),
            }
    return out


EFORMS_CORPORA = AWARD_FILES


def key_of(name: str) -> tuple[str, bool]:
    norm = normalize_de_name(name)
    return company_key(norm["head"], norm["form_class"]), norm["consortium"]


def main() -> None:
    awarded: dict[str, set[str]] = {}
    spellings: dict[str, Counter] = {}
    group: dict[str, str] = {}
    buyer_of: dict[str, str] = {}
    buyer_names: dict[str, Counter] = {}
    seen: set[str] = set()
    n_notices = n_sole = 0

    def add(pub: str, winners: list[str], buyer: str | None) -> None:
        # Every award counts for its buyer group; only awards with a
        # published winner count for firms.
        nonlocal n_notices, n_sole
        group[pub] = buyer_group(buyer)
        buyer_of[pub] = buyer_key(buyer)
        buyer_names.setdefault(buyer_of[pub], Counter())[buyer or ""] += 1
        winners = [w for w in winners if not is_placeholder_name(w)]
        if not winners:
            return
        n_notices += 1
        key = sole_winner([key_of(w) for w in winners])
        if key is None:
            return
        n_sole += 1
        awarded.setdefault(key, set()).add(pub)
        spellings.setdefault(key, Counter())[winners[0]] += 1

    for a in json.loads((RAW / "deu_denominator.json").read_text()):
        pub = canon_pub(a["pub"])
        if pub and pub.split("-")[1] in YEARS and pub not in seen:
            seen.add(pub)
            add(pub, [c["name"] for c in a["contractors"]], a.get("buyer"))
    n_bulk = len(seen)
    for fname in EFORMS_CORPORA:
        for a in api.load_raw(RAW / fname):
            pub = canon_pub(a.get("publication-number"))
            winners = api.vals(a, "winner-name")
            if pub and pub.split("-")[1] in YEARS and pub not in seen:
                seen.add(pub)
                add(pub, winners, (api.vals(a, "buyer-name") or [None])[0])
    print(
        f"award notices: {len(seen)} ({n_bulk} bulk), with a winner: {n_notices}, "
        f"single firm: {n_sole}"
    )

    modified: dict[str, set[str]] = {}
    by_mod_year: dict[str, Counter] = {}  # change orders per contractor and year
    mod_years: set[str] = set()
    reached: set[str] = set()  # contracts a modification reaches, attributed or not
    for r in json.loads((RAW / "change_orders_parsed.json").read_text()):
        mod_years.add(r["mod"].split("-")[1])
        if r.get("status") != "ok" or r.get("buyer_match") not in SAME_BUYER:
            continue
        if canon_pub(r.get("orig_pub")):
            reached.add(canon_pub(r["orig_pub"]))
        if not r.get("contractor") or r.get("contractor_ambiguous") or r.get("consortium"):
            continue
        by_mod_year.setdefault(r["mod"].split("-")[1], Counter())[r["company_key"]] += 1
        pub = canon_pub(r.get("orig_pub"))
        if pub and pub.split("-")[1] in YEARS:
            modified.setdefault(r["company_key"], set()).add(pub)

    merges = merge_unclassed(set(awarded) | set(modified))
    for src, dst in merges.items():
        for side in (awarded, modified):
            if src in side:
                side.setdefault(dst, set()).update(side.pop(src))
    print(f"unclassed spellings merged: {len(merges)}")
    summary, rows, dropped = share_table(awarded, modified, group, buyer=buyer_of)
    check_share(rows, dropped)
    n_mod = sum(r["modified"] for r in rows)
    print(f"modified contracts in the denominator: {n_mod}, outside it: {dropped}")
    print(f"summary: {summary}")
    for r in rows:
        # The most frequent published spelling, after any merge.
        names = Counter()
        for k in [r["key"], *[s for s, d in merges.items() if d == r["key"]]]:
            names.update(spellings.get(k, Counter()))
        r["display"] = names.most_common(1)[0][0] if names else r["key"]

    # Leads: buyer rates from mature contracts, expected changes on open
    # contracts, change orders already arriving (tender_model.change_leads).
    last = max(mod_years)
    mature, open_ = set(YEARS[:2]), set(YEARS[-2:])
    recent: Counter = Counter()
    for k, n in by_mod_year.get(last, Counter()).items():
        recent[merges.get(k, k)] += n
    award_info = {p: (p.split("-")[1], buyer_of[p], group[p]) for p in seen}
    rates, g_rates, n_mature = buyer_rates(award_info, reached, mature)
    dates = contract_dates()
    as_of = max((d["decided"] for d in dates.values() if d.get("decided")), default=None)
    leads = contractor_leads(awarded, award_info, rates, open_, dict(recent), dates, as_of)
    display = {r["key"]: r["display"] for r in rows}
    bname = {b: c.most_common(1)[0][0] for b, c in buyer_names.items()}
    for lead in leads:
        lead["display"] = display.get(lead["key"], lead["key"])
        lead["main_buyer"] = bname.get(lead["main_buyer"], lead["main_buyer"])
        for c in lead["contracts"]:
            c["own_rate"] = n_mature.get(c["buyer"], 0) > 0  # else the group's rate
            c["buyer"] = bname.get(c["buyer"], c["buyer"])
    classes = Counter(lead["class"] for lead in leads)
    top_buyers = sorted(
        (b for b, n in n_mature.items() if n >= MIN_MATURE),
        key=lambda b: -rates[b],
    )[:8]
    print(f"leads: {dict(classes)}")

    # The verdicts under other reasonable choices: a finding that holds
    # only under one specification is not reported as a finding.
    variants = {
        "expecting from the two buyer groups only": {"buyer": None},
        "testing every firm with 10 or more contracts": {"buyer": buyer_of, "min_awards": 10},
        "keeping each firm's own contracts in its buyers' rates": {
            "buyer": buyer_of,
            "leave_out": False,
        },
    }
    sensitivity = []
    for label, kw in variants.items():
        s_v, rows_v, _ = share_table(awarded, modified, group, **kw)
        flagged = [r["key"] for r in rows_v if r["verdict"] in ("above", "below")]
        sensitivity.append(
            {"variant": label, "firms_tested": s_v["firms_tested"], "flagged": flagged}
        )
        print(f"sensitivity {label}: {s_v['firms_tested']} tested, {len(flagged)} flagged")

    # Share modified by award year and buyer group, over every award (with
    # or without a published winner): the buyer effect at a glance, and how
    # recent contracts had less time to be modified.
    by_year: dict[tuple[str, str], list[int]] = {}
    for p in seen:
        cell = by_year.setdefault((p.split("-")[1], group[p]), [0, 0])
        cell[0] += 1
        cell[1] += p in reached
    all_rates = {}
    for g in ("deutsche_bahn", "other"):
        n = sum(v[0] for (_, gg), v in by_year.items() if gg == g)
        k = sum(v[1] for (_, gg), v in by_year.items() if gg == g)
        all_rates[g] = {"awards": n, "modified": k, "share": round(k / n, 5) if n else 0.0}
    print(f"all awards by group: {all_rates}")
    payload = json.loads(OUT.read_text())
    payload["modification_share"] = {
        "award_years": list(YEARS),
        "modification_years": sorted(mod_years),
        "awards_denominator": n_sole,
        "awards_with_winner": n_notices,
        "awards_all": len(seen),
        "modified_in_denominator": n_mod,
        "modified_outside_denominator": dropped,
        "summary": summary,
        "all_awards": all_rates,
        "leads": {
            "mature_years": sorted(mature),
            "open_years": sorted(open_),
            "recent_year": last,
            "classes": dict(classes),
            "group_rates": {g: round(v, 4) for g, v in g_rates.items()},
            "as_of": as_of,
            "averages": lead_averages(leads),
            # Share of all mature contracts with a change order (chart line).
            "overall_rate": round(
                sum(p in reached for p, i in award_info.items() if i[0] in mature)
                / max(1, sum(1 for i in award_info.values() if i[0] in mature)),
                4,
            ),
            "rows": [x for x in leads if x["class"] == "hot"][:SHOWN]
            + [x for x in leads if x["class"] == "warm"][:SHOWN],
            "buyers": [
                {"display": bname[b], "rate": round(rates[b], 4), "mature_awards": n_mature[b]}
                for b in top_buyers
            ],
        },
        "sensitivity": sensitivity,
        "by_award_year": [
            {"year": y, "group": g, "awards": n, "modified": k}
            for (y, g), (n, k) in sorted(by_year.items())
        ],
        "contractors_with_awards": len(rows),
        "contractors": rows[:40],
        # Firms whose count differs from the share expected from their
        # buyers (exact test, Benjamini-Hochberg), most modified first.
        "notable": [r for r in rows if r["verdict"] in ("above", "below")],
    }
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    for c in rows[:12]:
        print(
            f" {c['display'][:45]:45} {c['modified']:3}/{c['awarded']:4} "
            f"share={c['share_raw']:.3f} [{c['ci95'][0]:.3f},{c['ci95'][1]:.3f}] "
            f"expected={c['expected']:.3f} {c['verdict']}"
        )


if __name__ == "__main__":
    main()
