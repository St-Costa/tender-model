"""Rules of the call list: when a company's record and this week's tenders
give a reason to call. Facts about past bids only, never predictions."""

from __future__ import annotations

MIN_BUYER_BIDS = 2
MIN_CELL_BIDS = 3


def contrast(bands: dict[str, dict]) -> str | None:
    """Win rate with 2-5 bidders against 6+, said only when it is clear.

    Needs at least five bids on each side, at least one win with few bidders,
    and a win rate with few bidders at least 1.5 times the rate with many.
    """
    few_bids = bands["2-3"]["bids"] + bands["4-5"]["bids"]
    few_wins = bands["2-3"]["wins"] + bands["4-5"]["wins"]
    many_bids = bands["6-9"]["bids"] + bands["10+"]["bids"]
    many_wins = bands["6-9"]["wins"] + bands["10+"]["wins"]
    if few_bids < 5 or many_bids < 5 or few_wins == 0:
        return None
    if few_wins / few_bids < 1.5 * many_wins / many_bids:
        return None
    return (
        f"With up to five bidders it won {few_wins} of {few_bids}; "
        f"with six or more, {many_wins} of {many_bids}."
    )


def match_reason(
    buyer_bids: int, cell_bids: int, work_type: str, region: str
) -> tuple[str, int, int] | None:
    """Why a new tender concerns a company: (reason, strength, earlier bids), or None.

    A buyer it has bid for at least twice is the stronger link; otherwise the
    same kind of work in the same region, at least three times.
    """
    if buyer_bids >= MIN_BUYER_BIDS:
        return f"it has bid on {buyer_bids} earlier tenders from this buyer", 2, buyer_bids
    if cell_bids >= MIN_CELL_BIDS:
        return f"it has bid on {cell_bids} tenders for {work_type} in {region}", 1, cell_bids
    return None
