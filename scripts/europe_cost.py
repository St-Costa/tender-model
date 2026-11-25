"""What crowded tenders cost bidders, by country (EU award notices, 2025).

For every award notice with a winning value, each of the n bidders spends
c x value to prepare its bid and expects M / n x value of margin
(win chance 1/n). On a long shot (n >= 6 at the base scenario) the expected
loss per bid is (c - M / n) x value (tender_model.decision). Summed over all
bidders of all long-shot tenders it is what crowded tenders cost bidders,
net of the margin the winners can expect.

Values are taken as published. Sweden and Poland publish in SEK and PLN;
they are converted at the ECB 2025 annual average rates below. Lower
bound: only notices with a published value and bidder count.

Usage:
    uv run python scripts/europe_cost.py
Reads data/ted.duckdb (table europe). Writes docs/model/europe_cost.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

from tender_model import decision as D

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "europe_cost.json"
# Euros per unit of local currency: ECB euro reference rates, 2025 annual
# average (SEK 11.0671, PLN 4.2397 per euro), as published by the Bank of Finland:
# https://www.suomenpankki.fi/en/statistics/interest-rates-and-exchange-rates/exchange-rates/average-annual-exchange-rates-for-the-year-2025/
EUR_PER = {"SWE": 1 / 11.0671, "POL": 1 / 4.2397}


def country_cost(rows: list[tuple[int, float]], to_eur: float) -> dict:
    bids = sum(n for n, _ in rows)
    long_rows = [(n, v) for n, v in rows if D.BASE.is_long_shot(n)]
    long_bids = sum(n for n, _ in long_rows)
    loss = {s.name: sum(n * s.expected_loss(n, v) for n, v in rows) * to_eur for s in D.SCENARIOS}
    # Shown on the page: what the losing bids on crowded tenders cost to prepare. It needs
    # only the bid cost (published surveys), not the margin; "crowded" stays 6+ bidders.
    crowded = D.BASE.min_bidders()
    lost = {s.name: D.lost_bid_cost(rows, s.c, crowded) * to_eur for s in D.SCENARIOS}
    return {
        "tenders": len(rows),
        "bids": bids,
        "long_shot_tenders": len(long_rows),
        "long_shot_bids": long_bids,
        "share_bids_long_shot": long_bids / bids if bids else None,
        "loss_eur": loss,
        "lost_bid_cost_eur": lost,
        "loss_per_long_shot_bid_eur": loss["base"] / long_bids if long_bids else None,
    }


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    data = con.execute(
        "SELECT country, n_bidders, winner_value FROM europe "
        "WHERE winner_value > 0 AND n_bidders >= 1"
    ).fetchall()
    con.close()
    by: dict[str, list[tuple[int, float]]] = {}
    for c, n, v in data:
        by.setdefault(c, []).append((n, v))
    result = {
        "scenario": {"c": D.BASE.c, "m": D.BASE.m, "min_bidders": D.BASE.min_bidders()},
        "eur_per_local": EUR_PER,
        "countries": {
            c: country_cost(rows, EUR_PER.get(c, 1.0))
            for c, rows in sorted(by.items(), key=lambda kv: -len(kv[1]))
        },
    }
    OUT.write_text(json.dumps(result, indent=2))
    for c, v in result["countries"].items():
        print(
            c,
            v["tenders"],
            f"{v['share_bids_long_shot']:.0%}",
            f"{v['loss_eur']['base'] / 1e6:.1f} MEUR",
            f"{(v['loss_per_long_shot_bid_eur'] or 0) / 1e3:.0f} kEUR/bid",
        )


if __name__ == "__main__":
    main()
