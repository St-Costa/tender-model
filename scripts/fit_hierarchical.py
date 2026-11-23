"""Full hierarchical fit on all usable Swedish tenders (layer 3 at scale).

Strength-only (no features) NumPyro model: theta_i ~ Normal(mu, tau).
Saves per-firm posterior mean/sd and mu/tau summaries to
docs/model/hierarchical.json. Intended as a background run (NUTS on
~1,200 firms x ~1,150 tenders takes tens of minutes on CPU).

Usage:
    uv run python scripts/fit_hierarchical.py --warmup 300 --samples 300
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import duckdb

from tender_model import model as M

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "hierarchical.json"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--warmup", type=int, default=300)
    ap.add_argument("--samples", type=int, default=300)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    con = duckdb.connect(str(DB), read_only=True)
    rows = con.execute("SELECT publication_number, winner FROM tenders").fetchall()
    recs = []
    for pub, winner in rows:
        bids = con.execute("SELECT firm FROM bids WHERE tender_id = ?", [pub]).fetchall()
        tenderers = [b[0] for b in bids]
        if winner in tenderers:
            recs.append({"tenderers": tenderers, "winner": winner})
    con.close()
    data = M.build_choice_data(recs)
    print(f"firms={len(data.firms)} tenders={len(data.tenders)}", flush=True)
    post = M.fit_hierarchical(
        data, num_warmup=args.warmup, num_samples=args.samples, seed=args.seed
    )
    theta = post["theta"]
    mean, sd = theta.mean(axis=0), theta.std(axis=0)
    # Only firms with >=3 bids get a row (others are prior-dominated).
    import collections

    bids = collections.Counter(f for r in recs for f in r["tenderers"])
    firms = [
        {"firm": f, "bids": bids[f], "mean": round(float(mean[data.index[f]]), 3),
         "sd": round(float(sd[data.index[f]]), 3)}
        for f in data.firms
        if bids[f] >= 3
    ]
    firms.sort(key=lambda r: -r["mean"])
    out = {
        "warmup": args.warmup,
        "samples": args.samples,
        "seed": args.seed,
        "parameterization": "non-centered, sum-to-zero (mu dropped as unidentified)",
        "tau_mean": round(float(post["tau"].mean()), 3),
        "sigma_eta_mean": round(float(post["sigma_eta"].mean()), 3),
        "firms": firms,
    }
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"wrote {len(firms)} firms; tau={out['tau_mean']} sigma_eta={out['sigma_eta_mean']}")


if __name__ == "__main__":
    main()
