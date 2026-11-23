"""Weekly signal (layer 4 wired): who to call on newly published tenders.

Train win model + count + propensity on 2024-2025; score the 20 most
recent 2026 tenders by winner decision date. Primary 3-feature spec
(cpv_fit, home_nuts3, buyer_hist). For each (firm, tender) among the 40
most active train firms, ex-ante win prob via Monte Carlo over sampled
competitor fields (seed fixed).

Writes docs/output/weekly_signal.json + .md (git-tracked).
Honest limit: win model has no OOS edge (see results-1-2-3.md); the
signal shows the machinery working, not picks to sell on.
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np

from tender_model import award_xml as AX
from tender_model import features as F
from tender_model import model as M
from tender_model import participation as P
from tender_model import tenders as T

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT_JSON = ROOT / "docs" / "output" / "weekly_signal.json"
OUT_MD = ROOT / "docs" / "output" / "weekly_signal.md"
FLAGS = AX.load_flags(ROOT / "data" / "raw")

N_NEW = 20
N_FIRMS = 40
DRAWS = 100
SEED = 0


def load(year: str) -> list[dict]:
    con = duckdb.connect(str(DB), read_only=True)
    rows = con.execute(
        "SELECT publication_number, winner, cpv, nuts, buyer, value, criterion,"
        " decision_date FROM tenders"
    ).fetchall()
    recs = []
    for pub, winner, cpv, nuts, buyer, value, crit, ddate in rows:
        if T.notice_year(pub) != year:
            continue
        bids = con.execute("SELECT firm FROM bids WHERE tender_id = ?", [pub]).fetchall()
        tenderers = [b[0] for b in bids]
        entry = FLAGS.get(pub.split("#")[0], {})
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
                "decision_date": ddate or "",
                "has_quality": any(
                    "quality" in c for cs in (entry.get("lots") or {}).values() for c in cs
                ),
                "has_env": bool(entry.get("env")),
            }
        )
    con.close()
    return recs


KEEP = None  # v2 spec uses all 5 featurize outputs; ex_ante slices nothing.


def main() -> None:
    rng = np.random.default_rng(SEED)
    train = load("2024") + load("2025")
    new = sorted(load("2026"), key=lambda r: r["decision_date"])[-N_NEW:]
    train_data = M.build_choice_data(train)
    profiles = F.build_profiles(train)
    X_train = [np.array([F.featurize(r, f, profiles) for f in r["tenderers"]]) for r in train]
    theta, beta = M.fit_map_with_features(train_data, X_train)
    theta_by_firm = {f: float(theta[train_data.index[f]]) for f in train_data.firms}
    count_beta = P.fit_poisson(
        [len(r["tenderers"]) for r in train], [P.tender_row(r) for r in train]
    )
    prop = P.fit_propensity_model(train)
    from collections import Counter

    counts = Counter(f for r in train for f in r["tenderers"])
    top_firms = [f for f, _ in counts.most_common(N_FIRMS)]

    opps = []
    for t in new:
        lam = max(2.0, P.predict_lam(count_beta, t))
        for f in top_firms:
            p = P.ex_ante_win_prob(
                f,
                t,
                theta_by_firm,
                beta,
                profiles,
                prop,
                lam,
                train_data.firms,
                rng,
                draws=DRAWS,
                keep=KEEP,
            )
            opps.append(
                {"firm": f, "tender": t["id"], "buyer": t["buyer"], "p_exante": round(float(p), 4)}
            )
    opps.sort(key=lambda o: -o["p_exante"])
    payload = {
        "new_tenders": [t["id"] for t in new],
        "firms_scored": len(top_firms),
        "draws": DRAWS,
        "seed": SEED,
        "top": opps[:30],
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    lines = [
        "# Weekly signal (machinery demo — win model has no OOS edge yet)",
        "",
        f"Scored {len(top_firms)} firms on {len(new)} recent 2026 tenders",
        f"({DRAWS} draws, seed {SEED}).",
        "",
        "| Firm | Tender | Buyer | P(ex-ante) |",
        "|---|---|---|---:|",
    ]
    for o in opps[:20]:
        lines.append(f"| {o['firm']} | {o['tender']} | {o['buyer']} | {o['p_exante']:.1%} |")
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote signal: {len(opps)} pairs; best {opps[0]}")


if __name__ == "__main__":
    main()
