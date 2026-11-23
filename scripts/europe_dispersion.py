"""Europe dispersion analysis (Day-3, layers 2 + 2b).

Reads the 7-country 2025 corpus from data/ted.duckdb (table europe):

- layer 2: OLS slope of log(winner/estimate) on ln(n) per country + pooled.
  Slope ~= -s. Intercept absorbs buyer optimism/pessimism.
- layer 2b: range-based sigma = mean((log high - log low) / d2(n)) per
  country, plus medians for the report.

Writes docs/model/europe.json (git-tracked numbers).

Usage:
    uv run python scripts/europe_dispersion.py
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np

from tender_model.dispersion import range_sigma, winner_discount_slope

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "europe.json"


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    rows = con.execute(
        "SELECT country, n_bidders, lowest, highest, estimate, winner_value FROM europe"
    ).fetchall()
    con.close()

    by_country: dict[str, list] = {}
    for r in rows:
        by_country.setdefault(r[0], []).append(r[1:])

    out: dict = {"countries": {}, "pooled_slope": None}
    all_n, all_w, all_e = [], [], []
    for country, rs in sorted(by_country.items()):
        arr = np.array(
            [(r[0], r[4], r[3]) for r in rs if r[0] and r[4] and r[3]],
            dtype=float,
        )
        slope = None
        if len(arr) >= 10:
            try:
                slope = winner_discount_slope(arr[:, 0], arr[:, 1], arr[:, 2])
            except ValueError:
                slope = None
        sigmas = []
        for n, low, high, _est, _win in rs:
            try:
                if low and high and n and n >= 2:
                    sigmas.append(range_sigma(float(low), float(high), int(n)))
            except (ValueError, TypeError):
                continue
        sigmas = [s for s in sigmas if 0 < s < 1.0]  # drop absurd ranges
        out["countries"][country] = {
            "n_rows": len(rs),
            "n_slope": slope["n"] if slope else 0,
            "slope": slope["slope"] if slope else None,
            "intercept": slope["intercept"] if slope else None,
            "r2": slope["r2"] if slope else None,
            "slope_se": slope["se"] if slope else None,
            "slope_ci95": slope["ci95"] if slope else None,
            "sigma_median": float(np.median(sigmas)) if sigmas else None,
            "sigma_n": len(sigmas),
        }
        all_n.extend([r[0] for r in rs if r[0] and r[4] and r[3]])
        all_w.extend([r[4] for r in rs if r[0] and r[4] and r[3]])
        all_e.extend([r[3] for r in rs if r[0] and r[4] and r[3]])

    if len(all_n) >= 10:
        out["pooled_slope"] = winner_discount_slope(
            np.array(all_n), np.array(all_w), np.array(all_e)
        )
    OUT.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
