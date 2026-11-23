"""Account list + one-page briefs (Day 5, layer 5).

Descriptive (in-sample) build: feature model trained on all usable
tenders; per-bid win probs are the model's fitted values, NOT
out-of-sample predictions (the gate in validation.json failed — every
brief carries that limit plus the bankruptcy unchecked limit).

Ranks firms by avoidable bid cost at the base scenario (c=0.6%, M=3%,
p*=20%) with the full sensitivity grid from docs/model/thresholds.md.

Usage:
    uv run python scripts/build_accounts.py --top 30
Writes docs/output/accounts.json and docs/output/briefs/*.md (git-tracked).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import duckdb
import numpy as np

from tender_model import award_xml as AX
from tender_model import decision as D
from tender_model import features as F
from tender_model import model as M

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT_DIR = ROOT / "docs" / "output"
BRIEFS = OUT_DIR / "briefs"
HIER = ROOT / "docs" / "model" / "hierarchical.json"
FLAGS = AX.load_flags(ROOT / "data" / "raw")

BASE_C, BASE_M = 0.006, 0.03
SCENARIOS = [(0.01, 0.02), (0.006, 0.03), (0.004, 0.04)]
# Primary v2 spec: all 5 featurize outputs (cpv, dist, buyer, mervarde, opp_size).


def load_all(con) -> list[dict]:
    rows = con.execute(
        "SELECT publication_number, winner, cpv, nuts, buyer, value, criterion FROM tenders"
    ).fetchall()
    recs = []
    for pub, winner, cpv, nuts, buyer, value, crit in rows:
        bids = con.execute("SELECT firm FROM bids WHERE tender_id = ?", [pub]).fetchall()
        tenderers = [b[0] for b in bids]
        if winner in tenderers:
            recs.append(
                {
                    "id": pub,
                    "tenderers": tenderers,
                    "winner": winner,
                    "cpv": cpv,
                    "nuts": nuts,
                    "buyer": buyer,
                    "value": value,
                    "criterion": AX.lot_criterion(FLAGS, pub, crit),
                }
            )
    return recs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=30)
    args = ap.parse_args()

    con = duckdb.connect(str(DB), read_only=True)
    recs = load_all(con)
    con.close()
    data = M.build_choice_data(recs)
    profiles = F.build_profiles(recs)
    X = [np.array([F.featurize(r, f, profiles) for f in r["tenderers"]]) for r in recs]
    theta, beta = M.fit_map_with_features(data, X)
    hier = json.loads(HIER.read_text()) if HIER.exists() else {"firms": []}
    hier_by_firm = {r["firm"]: r for r in hier.get("firms", [])}
    probs_all = M.predict_with_features(theta, beta, data, X)

    per_firm: dict[str, dict] = {}
    for r, p in zip(recs, probs_all, strict=False):
        for f, pi in zip(r["tenderers"], p, strict=False):
            d = per_firm.setdefault(
                f,
                {"bids": 0, "wins": 0, "exp": 0.0, "probs": [], "values": [], "won": [], "ex": []},
            )
            d["bids"] += 1
            d["wins"] += int(f == r["winner"])
            d["exp"] += float(pi)
            d["probs"].append(float(pi))
            d["values"].append(r["value"])
            d["won"].append(f == r["winner"])
            if pi < BASE_C / BASE_M:
                d["ex"].append(
                    {
                        "p": float(pi),
                        "id": r["id"],
                        "buyer": r["buyer"],
                        "n": len(r["tenderers"]),
                        "value": r["value"],
                        "url": f"https://ted.europa.eu/en/notice/{r['id']}/xml",
                    }
                )

    rows = []
    for firm, d in per_firm.items():
        if d["bids"] < 5:
            continue
        cost, n_low, _ = D.avoidable_cost(d["probs"], d["values"], BASE_C, BASE_M)
        pstar = BASE_C / BASE_M
        low_wins = sum(1 for p, w in zip(d["probs"], d["won"], strict=False) if p < pstar and w)
        h = hier_by_firm.get(firm)
        strength = f"{h['mean']:+.2f}±{h['sd']:.2f} (post.)" if h else "n/a (<3 bids)"
        sens = {
            f"c={c},M={m}": D.avoidable_cost(d["probs"], d["values"], c, m)[0] for c, m in SCENARIOS
        }
        rows.append(
            {
                "firm": firm,
                "bids": d["bids"],
                "wins": d["wins"],
                "expected": round(d["exp"], 2),
                "strength": strength,
                "below20": n_low,
                "below20_won": low_wins,
                "avoidable_base": round(cost),
                "sensitivity": {k: round(v) for k, v in sens.items()},
                "competitors": D.usual_competitors(firm, recs),
                "curve": D.selectivity_curve(d["probs"], d["won"], [0.1, 0.2, 0.3, 0.5]),
                "examples": sorted(d["ex"], key=lambda e: e["p"])[:3],
            }
        )
    rows.sort(key=lambda r: -r["avoidable_base"])
    top = rows[: args.top]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    BRIEFS.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "accounts.json").write_text(json.dumps(top, indent=2, ensure_ascii=False))
    for r in top:
        lines = [
            f"# {r['firm']}",
            "",
            "> Descriptive brief (in-sample fitted probs). The win model has no",
            "> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the",
            "> bankruptcy gate is unchecked (see docs/data/company-status.md).",
            "> Avoidable cost is a lower bound (TED covers above-threshold tenders only).",
            "",
            f"- Bids {r['bids']}, wins {r['wins']}, expected {r['expected']}.",
            f"- Strength (hierarchical posterior): {r['strength']}.",
            f"- Bids with p < 20% (won): {r['below20']} ({r['below20_won']}).",
            f"- Avoidable cost (base c=0.6%, M=3%): {r['avoidable_base'] / 1e6:.1f} MSEK.",
            f"- Sensitivity: {r['sensitivity']}.",
            f"- Usually against: {', '.join(f'{n} ({c})' for n, c in r['competitors'])}.",
            f"- Selectivity: {r['curve']}.",
            "",
            "## Low-probability tenders",
        ]
        for e in r["examples"]:
            v = f"{e['value'] / 1e6:.0f} MSEK" if e["value"] else "value n/a"
            lines.append(f"- p={e['p']:.0%} {e['id']} {e['buyer']} {e['n']} bidders {v}")
            lines.append(f"  {e['url']}")
        (BRIEFS / f"{r['firm'][:60]}.md").write_text("\n".join(lines), encoding="utf-8")
    top0 = top[0]
    msg = f"wrote {len(top)} accounts; top: {top0['firm']} {top0['avoidable_base'] / 1e6:.1f} MSEK"
    print(msg)


if __name__ == "__main__":
    main()
