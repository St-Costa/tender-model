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


def lead_class(strength: int | None) -> str:
    """HOT: a new tender this week from a buyer the company bid for before.
    WARM: a new tender this week of its usual work in its usual region.
    COLD: nothing new this week."""
    return {2: "hot", 1: "warm"}.get(strength or 0, "cold")


def win_rates(bands: dict[str, dict]) -> tuple[int, int, int, int]:
    """(wins, bids) with up to five bidders, then with six or more."""
    few = (bands["2-3"]["wins"] + bands["4-5"]["wins"], bands["2-3"]["bids"] + bands["4-5"]["bids"])
    many = (
        bands["6-9"]["wins"] + bands["10+"]["wins"],
        bands["6-9"]["bids"] + bands["10+"]["bids"],
    )
    return few[0], few[1], many[0], many[1]


def why_text(bands: dict[str, dict]) -> str:
    """The company's pattern in plain words: crowded tenders, and how it does there."""
    fw, fb, mw, mb = win_rates(bands)
    won = "won none" if mw == 0 else f"won {mw}"
    head = f"Bid on {mb} tenders with 6+ competitors and {won}."
    if fb >= 5:
        return f"{head} With fewer competitors they win {fw / fb:.0%}."
    return head


def verdict(expected_bidders: float, p_six_or_more: float) -> str:
    """Forecast verdict for a new tender: crowded, good odds, or in between.

    Likely crowded: six or more bidders is more likely than not (a long shot
    at the base bid cost and margin). Good odds: four or fewer expected.
    """
    if p_six_or_more >= 0.5:
        return "crowded"
    if expected_bidders <= 4:
        return "good"
    return "average"


def story_holds(bands: dict[str, dict]) -> bool:
    """True when the company's own record fits the reason to call.

    Its win rate against six or more bidders must be below its rate with
    fewer bidders, or, with fewer than five bids against fewer bidders,
    below 1 in 6 (the long-shot threshold).
    """
    fw, fb, mw, mb = win_rates(bands)
    if mb == 0:
        return False
    if fb >= 5:
        return mw / mb < fw / fb
    return mw / mb < 1 / 6
