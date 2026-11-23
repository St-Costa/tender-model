"""Decision layer 5: bid iff p > c/M; avoidable cost; selectivity curve.

Per firm: avoidable bid cost = sum over bids made with p < p* of
(c - p*M) * value. With c = 0.5% and M = 5% the threshold is p* = 10%;
the report always shows the sourced scenarios from docs/model/thresholds.md
(base 0.6%/3% -> 20%) as a sensitivity table, never a single ratio.
"""

from __future__ import annotations


def avoidable_cost(
    probs: list[float], values: list[float | None], c: float, m: float
) -> tuple[float, int, int]:
    """Returns (cost, n_below, n_below_won_placeholder).

    Wins are counted by the caller (it knows the winner); this helper only
    sums the cost term over bids with p < c/m and published value.
    """
    pstar = c / m
    cost, n_below = 0.0, 0
    for p, v in zip(probs, values, strict=False):
        if p < pstar and v and v > 0:
            cost += (c - p * m) * v
            n_below += 1
    return cost, n_below, 0


def selectivity_curve(probs: list[float], won: list[bool], thresholds: list[float]) -> list[dict]:
    """Bids saved vs wins lost as the threshold moves (for the account brief)."""
    out = []
    for t in thresholds:
        saved = sum(1 for p in probs if p < t)
        lost = sum(1 for p, w in zip(probs, won, strict=False) if p < t and w)
        out.append({"threshold": t, "bids_saved": saved, "wins_lost": lost})
    return out


def usual_competitors(firm: str, records: list[dict], top: int = 5) -> list[tuple[str, int]]:
    """Firms most often met in the same tenders (co-bidding counts)."""
    from collections import Counter

    c: Counter = Counter()
    for r in records:
        if firm in r["tenderers"]:
            c.update(f for f in r["tenderers"] if f != firm)
    return c.most_common(top)
