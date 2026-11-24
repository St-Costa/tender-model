"""Step 8: share of contracts modified, per contractor.

Numerator: distinct 2022-2025 originals modified (from parsed rows,
buyer-checked, single contractor). Denominator: every German construction
award notice of 2022-2025 with that winning head (bulk packs for 2022-2023,
search-API corpora for 2024-2025). Beta-Binomial shrinkage so small
contractors are not ranked on one contract; 95% posterior intervals.

Usage: uv run python scripts/build_modification_share.py
Updates docs/output/change_orders.json with "modification_share".
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from scipy.stats import beta

from tender_model import ted_api as api
from tender_model.de_identity import normalize_de_name

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "output" / "change_orders.json"

YEARS = {"2022", "2023", "2024", "2025"}


def canon(pub: str | None) -> str | None:
    """Canonical publication number: bulk packs pad (000082-2022) while the
    search API does not (82-2022)."""
    if not pub or "-" not in pub:
        return None
    num, year = pub.rsplit("-", 1)
    return f"{int(num):d}-{year}" if num.isdigit() else pub


def main() -> None:
    denom = json.loads((RAW / "deu_denominator.json").read_text())
    awarded: Counter = Counter()
    names: dict[str, str] = {}
    den_by_pub: dict[str, list] = {}
    for a in denom:
        den_by_pub.setdefault(canon(a["pub"]) or a["pub"], []).append(a)
    for a in denom:
        for c in a["contractors"]:
            if c.get("consortium"):
                continue
            key = f"{c['head']}|{c['class']}"
            awarded[key] += 1
            names.setdefault(key, c["name"])
    # eForms years (2024-2025) come from the search-API corpora, already
    # filtered to construction awards.
    den_eforms: set[str] = set()
    for fname in ("DEU-awards-2024.json", "DEU-awards-2025.json"):
        p = RAW / fname
        if not p.exists():
            continue
        for a in api.load_raw(p):
            pub = canon(a.get("publication-number"))
            if pub:
                den_eforms.add(pub)
            for w in api.vals(a, "winner-name"):
                norm = normalize_de_name(w)
                key = f"{norm['head']}|{norm['form_class']}"
                if norm["consortium"]:
                    continue
                awarded[key] += 1
                names.setdefault(key, w)
    print(f"denominator: {len(denom)} bulk awards, contractor-notices: {sum(awarded.values())}")

    rows = json.loads((RAW / "change_orders_parsed.json").read_text())
    usable = [
        r
        for r in rows
        if r.get("buyer_match") in ("exact", "prefix", "db_group", "tokens", "alias")
        and r.get("contractor")
        and not r.get("contractor_ambiguous")
        and (canon(r.get("orig_pub") or r.get("resolved")) or "-").split("-")[1] in YEARS
    ]
    modified: dict[str, set] = {}
    for r in usable:
        pub = canon(r.get("orig_pub") or r.get("resolved"))
        if pub is None:
            continue
        modified.setdefault(r["company_key"], set()).add(pub)
    # Restrict to pubs covered by the denominator (coverage check).
    den_pubs = set(den_by_pub) | den_eforms
    for k in modified:
        modified[k] = {p for p in modified[k] if p in den_pubs}
    n_cov = sum(len(v) for v in modified.values())
    print(f"modified pubs in denominator coverage: {n_cov}")

    keys = [k for k in set(awarded) | set(modified)]
    pairs = [(len(modified.get(k, ())), awarded.get(k, 0)) for k in keys]
    tot_k = sum(k for k, _ in pairs)
    tot_n = sum(n for _, n in pairs)
    mean = tot_k / tot_n if tot_n else 0.0
    # Fixed-strength empirical Bayes: shrink toward the observed mean with
    # the weight of s awards. Moment-matching fails here (variance dominated
    # by a few DB-heavy contractors), which would park the prior at 22%.
    s = 10.0
    a, b = max(mean * s, 0.05), max((1 - mean) * s, 0.5)
    n_pubs = len({p for v in modified.values() for p in v})
    print(f"modified pubs: {n_pubs}, prior a={a:.2f} b={b:.2f}")

    table = []
    for k in keys:
        kk, n = len(modified.get(k, ())), awarded.get(k, 0)
        if n == 0:
            continue
        lo, hi = beta.ppf([0.025, 0.975], a + kk, b + n - kk)
        table.append(
            {
                "key": k,
                "display": names.get(k, k),
                "awarded": n,
                "modified": kk,
                "share_shrunk": round((a + kk) / (a + b + n), 4),
                "ci95": [round(float(lo), 4), round(float(hi), 4)],
            }
        )
    table.sort(key=lambda c: (-c["modified"], -c["share_shrunk"]))

    payload = json.loads(OUT.read_text())
    n_eforms = sum(
        len(api.load_raw(RAW / f))
        for f in ("DEU-awards-2024.json", "DEU-awards-2025.json")
        if (RAW / f).exists()
    )
    payload["modification_share"] = {
        "years": sorted(YEARS),
        "awards_denominator": len(denom) + n_eforms,
        "prior": {"a": round(a, 3), "b": round(b, 3)},
        "contractors": table[:40],
    }
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    print(f"contractors with denominator: {len(table)}")
    for c in table[:10]:
        print(
            f" {c['display'][:45]:45} {c['modified']:3}/{c['awarded']:3} "
            f"share={c['share_shrunk']:.3f} [{c['ci95'][0]:.3f},{c['ci95'][1]:.3f}]"
        )


if __name__ == "__main__":
    main()
