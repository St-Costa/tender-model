"""Rules of the lead list.

A lead is a contractor that prices many public tenders and loses most of
them. Its class says whether there is a reason to call this week, from the
chance that it bids on a tender published this week (tender_model.propensity):

- cold: no new tender they bid on with 10% or more chance;
- hot: such a tender, and it sharpens the pitch (see class_of);
- warm: such a tender that does not.

The 10% threshold: docs/model/results.md, section 2b.

Every statement is a fact about past bids or about a tender published this
week; the only forecast is the number of bidders (crowding model).
"""

from __future__ import annotations

# Long shot: six or more bidders (1/n below c/M at the base scenario).
CROWDED = 6
# Chance that a company bids on a new tender (propensity table): hot / warm.
WARM = 0.10


def pitch_of(
    loss_rate: float,
    avg_loss: float,
    crowded_rate: float | None,
    avg_crowded: float,
    crowded_bids: int,
) -> str:
    """Which proposition fits the company's own record.

    "waste": it loses more than the average company, or does worse than the
    average in tenders with six or more bids (with at least five such bids).
    Brickanta's bid/no-bid check: decide whether to bid before pricing.
    "capacity": it wins more than the average. Brickanta reads the tender,
    so the same team can price more of them.
    """
    worse_crowded = crowded_bids >= 5 and crowded_rate is not None and crowded_rate < avg_crowded
    return "waste" if loss_rate >= avg_loss or worse_crowded else "capacity"


def class_of(chance: float | None, pitch: str, crowded: bool | None) -> str:
    """Hot: a new tender they may well bid on that sharpens the pitch; warm: a new
    tender they may bid on; cold: none (chance below 10%).

    The tender sharpens the pitch when it is forecast crowded for a "waste"
    lead (a likely loss), or forecast thin for a "capacity" lead (a likely win).
    """
    if chance is None or chance < WARM:
        return "cold"
    sharp = crowded if pitch == "waste" else not crowded
    return "hot" if sharp else "warm"


ANGLE = {
    "waste": "Decide whether to bid, before pricing",
    "capacity": "Bid more tenders with the same team",
}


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
