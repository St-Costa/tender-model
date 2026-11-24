"""Rules of the lead list.

A lead is a contractor that prices many public tenders and loses most of
them. Its class says whether there is a reason to call this week:

- hot: a buyer it has bid for at least twice published a tender this week;
- warm: a tender of its usual work in its usual region was published;
- cold: nothing new this week.

Every statement is a fact about past bids or about a tender published this
week; the only forecast is the number of bidders (crowding model).
"""

from __future__ import annotations

MIN_BUYER_BIDS = 2
MIN_CELL_BIDS = 3
# Long shot: six or more bidders (1/n below c/M at the base scenario).
CROWDED = 6
# Chance that a company bids on a new tender (propensity table): hot / warm.
HOT = 0.20
WARM = 0.10


def match_reason(buyer_bids: int, cell_bids: int) -> tuple[int, int] | None:
    """How a new tender concerns a company: (strength, earlier bids), or None.

    Strength 2: it bid for this buyer at least twice. Strength 1: it bid at
    least three times on this kind of work in this region.
    """
    if buyer_bids >= MIN_BUYER_BIDS:
        return 2, buyer_bids
    if cell_bids >= MIN_CELL_BIDS:
        return 1, cell_bids
    return None


def lead_class(strength: int | None) -> str:
    return {2: "hot", 1: "warm"}.get(strength or 0, "cold")


def class_of(chance: float | None) -> str:
    """Hot: a new tender this week they bid on with 20%+ chance; warm: 10-20%; cold: none."""
    if chance is None or chance < WARM:
        return "cold"
    return "hot" if chance >= HOT else "warm"


def vs_avg(value: float, avg: float, relative: bool) -> tuple[str, str]:
    """Difference from the average as text and sign: ("+16%", "+"), ("-6 pts", "-") or ("~", "~").

    Relative for counts (tenders a year), percentage points for rates. Within
    10% (relative) or 3 points (rates) it is "about average".
    """
    if relative:
        d = value / avg - 1
        if abs(d) < 0.10:
            return "~", "~"
        return f"{d:+.0%}", "+" if d > 0 else "-"
    d = (value - avg) * 100
    if abs(d) < 3:
        return "~", "~"
    return f"{d:+.0f} pts", "+" if d > 0 else "-"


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


def rate_tone(rate: float | None, kind: str, compare: float | None = None) -> str:
    """Colour for a rate: "bad" (red), "good" (green) or "" (neutral).

    Loss rate: bad at 75% or more. Win rate against six or more bidders: bad
    below 1 in 6, or below the company's own rate with fewer bidders
    (`compare`). Win rate with fewer bidders: good at 25% or more.
    """
    if rate is None:
        return ""
    if kind == "loss":
        return "bad" if rate >= 0.75 else ""
    if kind == "crowded":
        worse = compare is not None and rate < compare
        return "bad" if rate < 1 / 6 or worse else ""
    return "good" if rate >= 0.25 else ""
