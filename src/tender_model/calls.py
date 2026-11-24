"""Rules of the lead list.

A lead is a contractor that prices many public tenders and loses most of
them. Its class says whether there is a reason to call this week, from the
chance that it bids on a tender published this week (tender_model.propensity):

- hot: 20% or more;
- warm: 10-20%;
- cold: no new tender at 10% or more.

Why these thresholds: docs/model/results.md, section 2b.

Every statement is a fact about past bids or about a tender published this
week; the only forecast is the number of bidders (crowding model).
"""

from __future__ import annotations

# Long shot: six or more bidders (1/n below c/M at the base scenario).
CROWDED = 6
# Chance that a company bids on a new tender (propensity table): hot / warm.
HOT = 0.20
WARM = 0.10


def class_of(chance: float | None) -> str:
    """Hot: a new tender this week they bid on with 20%+ chance; warm: 10-20%; cold: none."""
    if chance is None or chance < WARM:
        return "cold"
    return "hot" if chance >= HOT else "warm"


def tone_vs_avg(value: float, avg: float, higher_is_good: bool, relative: bool) -> str:
    """Colour of a figure against the average: "good", "bad" or "" when about average.

    About average: within 10% of it for counts (relative), within 3 percentage
    points for rates.
    """
    diff = value / avg - 1 if relative else value - avg
    if abs(diff) < (0.10 if relative else 0.03):
        return ""
    return "good" if (diff > 0) == higher_is_good else "bad"


def times_avg(value: float, avg: float) -> str:
    """A count against the average, as a multiple: "3x", "0.6x", or "~" near 1."""
    r = value / avg
    if abs(r - 1) < 0.10:
        return "~"
    return f"{r:.0f}×" if r >= 2 else f"{r:.1f}×"


def win_rates(bands: dict[str, dict]) -> dict[str, dict]:
    """Wins and bids with up to five bidders ("few") and with six or more ("crowded")."""
    few_w = bands["2-3"]["wins"] + bands["4-5"]["wins"]
    few_b = bands["2-3"]["bids"] + bands["4-5"]["bids"]
    many_w = bands["6-9"]["wins"] + bands["10+"]["wins"]
    many_b = bands["6-9"]["bids"] + bands["10+"]["bids"]
    return {
        "few": {"wins": few_w, "bids": few_b, "rate": few_w / few_b if few_b else None},
        "crowded": {"wins": many_w, "bids": many_b, "rate": many_w / many_b if many_b else None},
    }


def angle(expected_bidders: float | None, crowded_rate: float | None) -> str:
    """The proposition for the call, in one line (not a script).

    With a crowded tender coming, the angle is a go/no-go check before
    pricing; with a thin field, it is getting the bid right; with nothing
    new, it is fewer wasted bids overall.
    """
    if expected_bidders is None:
        return "Fewer wasted bids: assess every tender before pricing it."
    if expected_bidders >= CROWDED - 0.5:
        rate = f" (they win {crowded_rate:.0%} of those)" if crowded_rate is not None else ""
        return f"Go/no-go check before pricing: a crowded tender{rate}."
    return "A tender worth winning: check requirements and risks before pricing."
