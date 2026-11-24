"""Step 8: share of contracts modified, per contractor.

Numerator: distinct 2022-2023 originals modified (from parsed rows,
buyer-checked, single contractor). Denominator: every German construction
award notice of 2022-2023 with that winning head (deu_denominator.json).
Beta-Binomial shrinkage so small contractors are not ranked on one
contract; 95% posterior intervals.

Usage: uv run python scripts/build_modification_share.py
Updates docs/output/change_orders.json with "modification_share".
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from scipy.stats import beta

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "output" / "change_orders.json"

YEARS = {"2022", "2023"}


def main() -> None:
    denom = json.loads((RAW / "deu_denominator.json").read_text())
    awarded: Counter = Counter()
    names: dict[str, str] = {}
    for a in denom:
        for c in a["contractors"]:
            if c.get("consortium"):
                continue
            key = f"{c['head']}|{c['class']}"
            awarded[key] += 1
            names.setdefault(key, c["name"])
    print(f"denominator awards: {len(denom)}, contractor-notices: {sum(awarded.values())}")

    rows = json.loads((RAW / "change_orders_parsed.json").read_text())
    usable = [
        r
        for r in rows
        if r.get("buyer_match") in ("exact", "prefix", "db_group", "tokens", "alias")
        and r.get("contractor")
        and not r.get("contractor_ambiguous")
        and (r.get("orig_pub") or "").split("-")[1] in YEARS
    ]
    modified: dict[str, set] = {}
    for r in usable:
        modified.setdefault(r["company_key"], set()).add(r.get("orig_pub"))

    keys = [k for k in set(awarded) | set(modified)]
    pairs = [(len(modified.get(k, ())), awarded.get(k, 0)) for k in keys]
    tot_k = sum(k for k, _ in pairs)
    tot_n = sum(n for _, n in pairs)
    mean = tot_k / tot_n if tot_n else 0.0
    import statistics

    rates = [k / n for k, n in pairs if n > 0]
    var = statistics.pvariance(rates) if len(rates) > 1 else mean
    m_bar = tot_n / len(pairs) if pairs else 1.0
    excess = max(var - mean * (1 - mean) / m_bar, 1e-9)
    s = mean * (1 - mean) / excess - 1  # pseudo-count
    a, b = max(mean * s, 0.5), max((1 - mean) * s, 0.5)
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
    payload["modification_share"] = {
        "years": sorted(YEARS),
        "awards_denominator": len(denom),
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
