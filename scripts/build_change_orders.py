"""Step 7: contractor- and buyer-level analysis of German change orders.

Reads data/raw/change_orders_parsed.json.
Writes docs/output/change_orders.json + two example briefs.

Per contractor and buyer: modified contracts, modifications, the raw
number of modifications per modified contract, declared reasons and median
growth. Tables are ranked by modified contracts, not by the ratio, so a
firm is never ranked on one contract. (A gamma-Poisson shrinkage was tried
and dropped: its moment estimate hit the floor, b = 0.5, so it changed
nothing while the page claimed a correction.) Every table is shown with
and without Deutsche Bahn, which publishes most of the modifications.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from tender_model.de_buyers import SAME_BUYER, buyer_key, is_deutsche_bahn
from tender_model.de_identity import merge_unclassed
from tender_model.eforms_original import api_form
from tender_model.radar import CAUSES

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "output" / "change_orders.json"
BRIEFS = ROOT / "docs" / "output" / "change-orders"


def aggregate(ok: list[dict]):
    """Contractor and buyer tables over a row subset."""
    by_contractor: dict[str, dict] = defaultdict(
        lambda: {
            "contracts": set(),
            "mods": 0,
            "causes": Counter(),
            "growths": [],
            "buyers": Counter(),
            "spellings": Counter(),
            "db_mods": 0,
        }
    )
    by_buyer: dict[str, dict] = defaultdict(
        lambda: {
            "contracts": set(),
            "mods": 0,
            "causes": Counter(),
            "growths": [],
            "spellings": Counter(),
        }
    )
    for r in ok:
        ck = r.get("orig_pub") or r.get("resolved")
        bkey = buyer_key(r.get("mod_buyer"))
        b = by_buyer[bkey]
        b["spellings"][r.get("mod_buyer") or bkey] += 1
        b["contracts"].add(ck)
        b["mods"] += 1
        b["causes"][r["cause"]] += 1
        if r.get("growth_used") is not None:
            b["growths"].append((r["growth_source"], r["growth_used"]))
        if r.get("contractor") and not r.get("contractor_ambiguous"):
            c = by_contractor[r["company_key"]]
            c["spellings"][r["contractor"]] += 1
            c["contracts"].add(ck)
            c["mods"] += 1
            c["causes"][r["cause"]] += 1
            c["consortium"] = r.get("consortium", False)
            c["buyers"][r.get("mod_buyer")] += 1
            if is_deutsche_bahn(r.get("mod_buyer")):
                c["db_mods"] += 1
            if r.get("growth_used") is not None:
                c["growths"].append((r["growth_source"], r["growth_used"]))
    return by_contractor, by_buyer


def top_decile(ok: list[dict]) -> dict:
    """The 10% of changed contracts with the most change orders: their share
    of all change orders and the share of them let by Deutsche Bahn."""
    per = Counter(r.get("orig_pub") for r in ok)
    buyer = {r.get("orig_pub"): r.get("mod_buyer") for r in ok}
    ranked = [p for p, _ in per.most_common()]
    top = ranked[: max(1, len(ranked) // 10)]
    return {
        "mod_share": round(sum(per[p] for p in top) / sum(per.values()), 3) if per else 0.0,
        "db_share": round(sum(is_deutsche_bahn(buyer[p]) for p in top) / len(top), 3)
        if top
        else 0.0,
    }


def growth_summary(growths: list[tuple[str, float]]) -> dict:
    """Median growth (one figure per modification), with source counts."""
    vals = sorted(g for _, g in growths)
    return {
        "median_growth": round(vals[len(vals) // 2], 3) if vals else None,
        "growth_n": len(vals),
        "growth_n_text": sum(1 for s, _ in growths if s == "text"),
    }


def tables(by_contractor, by_buyer):
    contractors = []
    for key, c in by_contractor.items():
        n, k = len(c["contracts"]), c["mods"]
        contractors.append(
            {
                "key": key,
                "display": c["spellings"].most_common(1)[0][0],
                "consortium": c["consortium"],
                "contracts": n,
                "mods": k,
                "mods_per_contract": round(k / n, 1),
                "causes": dict(c["causes"]),
                **growth_summary(c["growths"]),
                "db_share": round(c["db_mods"] / k, 2) if k else 0.0,
                "top_buyers": [f"{x} ({v})" for x, v in c["buyers"].most_common(3)],
            }
        )
    contractors.sort(key=lambda c: (-c["contracts"], -c["mods"]))
    buyers = []
    for key, c in by_buyer.items():
        n, k = len(c["contracts"]), c["mods"]
        buyers.append(
            {
                "buyer": key,
                "display": c["spellings"].most_common(1)[0][0],
                "contracts": n,
                "mods": k,
                "causes": dict(c["causes"]),
                **growth_summary(c["growths"]),
            }
        )
    buyers.sort(key=lambda x: -x["mods"])
    return contractors, buyers


def main() -> None:
    rows = json.loads((RAW / "change_orders_parsed.json").read_text())
    ok = [r for r in rows if r.get("status") == "ok" and r.get("buyer_match") in SAME_BUYER]
    print(f"parsed: {len(rows)}, usable: {len(ok)}")
    merges = merge_unclassed({r["company_key"] for r in ok if r.get("company_key")})
    for r in ok:
        if r.get("company_key") in merges:
            r["company_key"] = merges[r["company_key"]]
    print(f"unclassed spellings merged: {len(merges)}")

    contracts = {r.get("orig_pub") or r.get("resolved") for r in ok}
    unattributed = sum(1 for r in ok if not r.get("contractor") or r.get("contractor_ambiguous"))

    by_contractor, by_buyer = aggregate(ok)
    contractors, buyers = tables(by_contractor, by_buyer)

    ok_nodb = [r for r in ok if not is_deutsche_bahn(r.get("mod_buyer"))]
    by_c_nodb, by_b_nodb = aggregate(ok_nodb)
    contractors_nodb, buyers_nodb = tables(by_c_nodb, by_b_nodb)

    # One record per modification (some link two notices), every status.
    per_mod = {r["mod"]: r for r in rows}
    by_year = Counter(m.split("-")[1] for m in per_mod)
    payload = {
        "modifications_total": len(per_mod),
        "modifications_by_year": dict(sorted(by_year.items())),
        "modifications_db": sum(
            1 for r in per_mod.values() if is_deutsche_bahn(r.get("mod_buyer"))
        ),
        "causes_all": dict(Counter(r["cause"] for r in per_mod.values()).most_common()),
        "modifications_usable": len(ok),
        "top_decile": top_decile(ok),
        "contracts_modified": len(contracts),
        "contracts_single_mod": sum(
            1
            for n in Counter(r.get("orig_pub") or r.get("resolved") for r in ok).values()
            if n == 1
        ),
        "unattributed_contractor": unattributed,
        "db_share": round(sum(1 for r in ok if is_deutsche_bahn(r.get("mod_buyer"))) / len(ok), 3)
        if ok
        else 0,
        "contractors": contractors[:50],
        # The average contractor with at least one change order (chart line).
        "contractor_avg_mods": round(sum(c["mods"] for c in contractors) / len(contractors), 1)
        if contractors
        else 0.0,
        "buyers": buyers[:30],
        "contractors_no_db": contractors_nodb[:20],
        "buyers_no_db": buyers_nodb[:20],
        "modifications_no_db": len(ok_nodb),
        "growth": growth_summary(
            [(r["growth_source"], r["growth_used"]) for r in ok if r.get("growth_used") is not None]
        ),
    }
    # modification_share (step 8) is merged in by build_modification_share.py;
    # preserve it across rebuilds.
    try:
        old = json.loads(OUT.read_text())
        for key in ("modification_share", "published_by_country"):
            if key in old:
                payload[key] = old[key]
    except FileNotFoundError:
        pass
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    print(f"contractors: {len(contractors)}, buyers: {len(buyers)}")
    print(f"wrote {OUT}")
    write_briefs(contractors, ok)


def write_briefs(contractors: list[dict], ok: list[dict]) -> None:
    BRIEFS.mkdir(parents=True, exist_ok=True)
    for old in BRIEFS.glob("*.md"):  # picks change between runs; no stale briefs
        old.unlink()
    label = dict(CAUSES.values()) | {"unknown": "no reason code given"}
    picks = [c for c in contractors if not c["consortium"] and c["contracts"] >= 3][:2]
    for c in picks:
        slug = re.sub(r"[^a-z0-9]+", "-", c["display"].lower()).strip("-")[:60]
        own = [r for r in ok if r.get("company_key") == c["key"]]
        years = sorted({r["mod"].split("-")[1] for r in own})
        per_contract = Counter(r.get("orig_pub") for r in own)
        lines = [
            f"# {c['display']}",
            "",
            f"German construction change orders published {years[0]}–{years[-1]}: "
            f"{num(c['mods'])} on {c['contracts']} contracts awarded to this firm alone "
            f"({c['mods_per_contract']} per contract). {c['db_share']:.0%} come from "
            "Deutsche Bahn group buyers.",
            "",
            "## Causes declared by the buyer",
            "",
        ]
        for cause, n in sorted(c["causes"].items(), key=lambda x: -x[1]):
            lines.append(f"- {label.get(cause, cause.replace('_', ' '))}: {num(n)}")
        if c["median_growth"] is not None:
            lines += [
                "",
                "## Growth",
                "",
                f"Median change {c['median_growth']:.1%} of the contract value, over the "
                f"{c['growth_n']} change orders whose amount can be read.",
            ]
        lines += ["", "## Contracts with the most change orders", ""]
        for pub, n in per_contract.most_common(3):
            lines.append(
                f"- {api_form(pub)}: {n} (https://ted.europa.eu/en/notice/-/detail/{api_form(pub)})"
            )
        lines += [
            "",
            "Source: TED modification notices, each linked to the award of the contract it "
            "changes. Generated by scripts/build_change_orders.py.",
        ]
        (BRIEFS / f"{slug}.md").write_text("\n".join(lines) + "\n")
        print(f"brief: {slug}.md")


def num(x: int) -> str:
    return f"{x:,}"


if __name__ == "__main__":
    main()
