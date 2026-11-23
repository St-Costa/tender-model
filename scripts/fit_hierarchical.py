"""Hierarchical bid-win model on all usable Swedish tenders (layer 3).

Strength-only NumPyro model: theta_i = tau * z_i, z_i ~ Normal(0, 1),
centred to sum to zero. Four chains of NUTS; reports the posterior of tau
(how much firms differ), per-firm strength with its interval, and the
convergence diagnostics (split R-hat, effective sample size).

Descriptive: fitted on all data, so it says how far apart firms are in the
past, not whether that predicts the future (that is docs/model/validation.json).

Usage:
    uv run python scripts/fit_hierarchical.py --warmup 500 --samples 500 --chains 4
Writes docs/model/hierarchical.json.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import duckdb
import numpy as np
from numpyro.diagnostics import effective_sample_size, split_gelman_rubin

from tender_model import model as M

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "hierarchical.json"
MIN_BIDS = 10


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--warmup", type=int, default=500)
    ap.add_argument("--samples", type=int, default=500)
    ap.add_argument("--chains", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    con = duckdb.connect(str(DB), read_only=True)
    names = dict(con.execute("SELECT firm, display_name FROM firms").fetchall())
    bids_by: dict[str, list[str]] = {}
    for tid, firm in con.execute("SELECT tender_id, firm FROM bids").fetchall():
        bids_by.setdefault(tid, []).append(firm)
    recs = [
        {"tenderers": sorted(bids_by[pub]), "winner": winner}
        for pub, winner in con.execute("SELECT publication_number, winner FROM tenders").fetchall()
    ]
    con.close()

    data = M.build_choice_data(recs)
    print(f"firms={len(data.firms)} tenders={len(data.tenders)}", flush=True)
    post = M.fit_hierarchical(
        data,
        num_warmup=args.warmup,
        num_samples=args.samples,
        seed=args.seed,
        num_chains=args.chains,
    )
    by_chain = post["_by_chain"]
    theta = post["theta"]
    mean, lo, hi = theta.mean(0), np.percentile(theta, 5, 0), np.percentile(theta, 95, 0)
    rhat_z = split_gelman_rubin(by_chain["z"])
    ess_z = effective_sample_size(by_chain["z"])

    counts = Counter(f for r in recs for f in r["tenderers"])
    firms = sorted(
        (
            {
                "name": names.get(f, f),
                "bids": counts[f],
                "mean": round(float(mean[data.index[f]]), 3),
                "interval90": [
                    round(float(lo[data.index[f]]), 3),
                    round(float(hi[data.index[f]]), 3),
                ],
            }
            for f in data.firms
            if counts[f] >= MIN_BIDS
        ),
        key=lambda r: -r["mean"],
    )
    tau = post["tau"]
    out = {
        "tenders": len(data.tenders),
        "firms": len(data.firms),
        "chains": args.chains,
        "warmup": args.warmup,
        "samples_per_chain": args.samples,
        "seed": args.seed,
        "parameterization": "non-centred, sum-to-zero",
        "tau": {
            "mean": round(float(tau.mean()), 3),
            "interval90": [round(float(np.percentile(tau, q)), 3) for q in (5, 95)],
        },
        "diagnostics": {
            "rhat_tau": round(float(split_gelman_rubin(by_chain["tau"])), 3),
            "ess_tau": round(float(effective_sample_size(by_chain["tau"])), 0),
            "rhat_z_max": round(float(np.max(rhat_z)), 3),
            "ess_z_min": round(float(np.min(ess_z)), 0),
        },
        "firms_min_bids": MIN_BIDS,
        "firms_listed": firms,
    }
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(json.dumps({k: v for k, v in out.items() if k != "firms_listed"}, indent=2))


if __name__ == "__main__":
    main()
