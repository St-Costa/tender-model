"""Decision layer: when is a bid a long shot, and what do long shots cost?

Bidding pays if p * M > c: win probability times margin (as a share of
contract value) exceeds the cost of preparing the bid (same unit). The
threshold is p* = c / M.

The bid-win model shows that, once the competitors are known, p is close
to 1/n (docs/model/results.md). The rule then needs no model at all:

    a bid is a long shot when 1/n < c / M, i.e. when n > M / c.

With the base scenario (c = 0.6%, M = 3%, docs/model/thresholds.md) that is
six or more bidders. The expected loss of a long shot, net of the expected
margin, is (c - M / n) * value.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    name: str
    c: float  # bid preparation cost, share of contract value
    m: float  # operating margin if won, share of contract value

    @property
    def threshold(self) -> float:
        return self.c / self.m

    def is_long_shot(self, n: int) -> bool:
        return 1.0 / n < self.threshold

    def min_bidders(self) -> int:
        """Smallest number of bidders that makes a bid a long shot."""
        n = 2
        while not self.is_long_shot(n):
            n += 1
        return n

    def expected_loss(self, n: int, value: float | None) -> float:
        """(c - M/n) * value for a long shot, else 0. Missing value gives 0."""
        if not value or value <= 0 or not self.is_long_shot(n):
            return 0.0
        return (self.c - self.m / n) * value


def lost_bid_cost(tenders: list[tuple[int, float]], c: float, crowded_from: int) -> float:
    """Cost of preparing the losing bids on crowded tenders: sum of (n - 1) * c * value.

    Needs only the bid cost c, not the margin: on a tender with n bidders, n - 1
    prepared a bid and lost it. Tenders without a value add nothing.
    """
    return sum((n - 1) * c * v for n, v in tenders if n >= crowded_from and v and v > 0)


def bidders_loss(tenders: list[tuple[int, float]], s: Scenario) -> float:
    """Net expected loss of all bidders on long shots: sum of n * (c - M/n) * value.

    `tenders` is (number of bidders, contract value). Tenders that are not long
    shots, or have no value, add nothing.
    """
    return sum(n * s.expected_loss(n, v) for n, v in tenders)


BASE = Scenario("base", 0.006, 0.03)
OPTIMISTIC = Scenario("optimistic", 0.004, 0.04)
CONSERVATIVE = Scenario("conservative", 0.010, 0.02)
SCENARIOS = (OPTIMISTIC, BASE, CONSERVATIVE)

BANDS = ((2, 3), (4, 5), (6, 9), (10, None))


def band_of(n: int) -> str:
    for lo, hi in BANDS:
        if n >= lo and (hi is None or n <= hi):
            return f"{lo}+" if hi is None else f"{lo}-{hi}"
    raise ValueError(f"no band for n={n}")


def usual_competitors(firm: str, records: list[dict], top: int = 5) -> list[tuple[str, int]]:
    """Firms most often met in the same tenders (co-bidding counts)."""
    c: Counter = Counter()
    for r in records:
        if firm in r["tenderers"]:
            c.update(f for f in r["tenderers"] if f != firm)
    return c.most_common(top)
