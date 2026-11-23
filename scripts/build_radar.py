"""Build the German variant radar (demo).

Reads data/raw/DEU-modif-2025.json + DEU-awards-2025.json, classifies each
modification by buyer-declared cause, links to the original award when the
original is in the 2025 corpus (contractor = award winner), aggregates by
buyer and contractor, and writes docs/output/radar.json + radar.md with
two example briefs.

Honest demo limits (also printed in radar.md): link rate to the 2025
corpus only; keyword subtags are v0 (LLM classifier + hand-check pending).
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from tender_model import radar as R
from tender_model import ted_api as api

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT_JSON = ROOT / "docs" / "output" / "radar.json"
OUT_MD = ROOT / "docs" / "output" / "radar.md"


def text_of(notice: dict, key: str) -> str:
    return " ".join(str(x) for x in api.vals(notice, key))


def main() -> None:
    mods = json.loads((RAW / "DEU-modif-2025.json").read_text())
    awards = json.loads((RAW / "DEU-awards-2025.json").read_text())
    winners = {}
    for a in awards:
        pub = a.get("publication-number")
        w = api.vals(a, "winner-name")
        if pub and w:
            winners[pub] = w[0]

    by_cause: Counter = Counter()
    by_buyer: Counter = Counter()
    buyer_value: dict[str, float] = {}
    by_contractor: Counter = Counter()
    linked, values = 0, []
    examples = []
    for m in mods:
        just = [j for j in api.vals(m, "modification-justification") if j]
        cause, _multi = R.cause_of(just)
        by_cause[cause] += 1
        buyer = (api.vals(m, "buyer-name") or ["?"])[0]
        by_buyer[buyer] += 1
        raw_vals = api.vals(m, "tender-value")
        v = R.mod_value(raw_vals[0]) if raw_vals else None
        if v:
            values.append(v)
            buyer_value[buyer] = buyer_value.get(buyer, 0.0) + v
        contractors = set()
        for prev in R.prev_links(m.get("modification-previous-notice-identifier")):
            if prev in winners:
                contractors.add(winners[prev])
        if contractors:
            linked += 1
            for c in contractors:
                by_contractor[c] += 1
        if len(examples) < 500:
            desc = text_of(m, "modification-description")[:400]
            examples.append(
                {
                    "id": m.get("publication-number"),
                    "buyer": buyer,
                    "cause": cause,
                    "sub": R.subtags(desc + " " + text_of(m, "modification-reason-description")),
                    "value": v,
                    "contractors": sorted(contractors),
                    "desc": desc,
                }
            )

    values_sorted = sorted(values)
    payload = {
        "modifications": len(mods),
        "linked_to_2025": linked,
        "with_value": len(values),
        "median_value": values_sorted[len(values_sorted) // 2] if values_sorted else None,
        "by_cause": dict(by_cause),
        "top_buyers_count": by_buyer.most_common(10),
        "top_buyers_value": sorted(buyer_value.items(), key=lambda kv: -kv[1])[:10],
        "top_contractors_linked": by_contractor.most_common(10),
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    top_b, top_b_n = by_buyer.most_common(1)[0]
    top_c = by_contractor.most_common(1)[0] if by_contractor else ("?", 0)
    b_ex = next((e for e in examples if e["buyer"] == top_b and e["value"]), None)
    c_ex = next((e for e in examples if top_c[0] in e["contractors"]), None)
    lines = [
        "# Variant radar (Germany 2025, demo)",
        "",
        f"- {len(mods)} modifications; {linked} linked to a 2025 award "
        f"({linked/len(mods):.1%}); {len(values)} with usable value.",
        f"- Median modification value: "
        f"{payload['median_value']/1e6:.2f} MEUR." if payload["median_value"] else "- n/a",
        f"- Causes (buyer-declared): {dict(by_cause)}.",
        "- Limits: most originals are pre-2025 (outside the corpus); subtags are",
        "  keyword v0 — LLM classifier + hand-check sample pending.",
        "",
        f"## Example: top buyer by count — {top_b} ({top_b_n})",
        f"- {b_ex['desc'][:300]}…" if b_ex else "- no valued example",
        "",
        f"## Example: top linked contractor — {top_c[0]} ({top_c[1]})",
        f"- {c_ex['desc'][:300]}…" if c_ex else "- no example",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    short = {k: v for k, v in payload.items() if k != "top_buyers_count"}
    print(json.dumps(short, indent=2)[:1500])


if __name__ == "__main__":
    main()
