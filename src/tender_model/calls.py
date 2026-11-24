"""Rules of the lead list: sales angles and lead classes.

A lead is a contractor that prices many public tenders. Each lead gets the
sales angles its own numbers support (`angles`), strongest first, and a
class (`class_of`):

- hot: a strong lead with an angle tied to a tender published this week;
- warm: a strong lead without such an angle this week;
- cold: a weaker lead (fewer than 1.5 times the average number of tenders a
  year, or no angle to call with).

Every angle is a fact about past bids or about a tender published this week,
paired with something Brickanta does (assess a tender before pricing, check
risks and contract, keep what was learned from earlier projects, read the
documents so the team can price more). Thresholds are documented in
docs/model/results.md.
"""

from __future__ import annotations

# Long shot: six or more bids (1/n below c/M at the base scenario).
CROWDED = 6
# A new tender is a reason to call when the chance the lead bids is 10%+.
WARM = 0.10
# A strong lead prices at least 1.5 times the average number of tenders a year
# (about 8 a year) and has at least one angle.
STRONG_VOLUME = 1.5
TIED_TO_TENDER = {"long_shot", "good_odds", "known_buyer"}
# Strength of each angle, for ordering leads within a class.
ANGLE_ORDER = [
    "long_shot",
    "known_buyer",
    "good_odds",
    "winning_less",
    "many_lost",
    "high_volume",
]


def win_rates(bands: dict[str, dict]) -> dict[str, dict]:
    """Wins and bids with up to five bids ("few") and with six or more ("crowded")."""
    few_w = bands["2-3"]["wins"] + bands["4-5"]["wins"]
    few_b = bands["2-3"]["bids"] + bands["4-5"]["bids"]
    many_w = bands["6-9"]["wins"] + bands["10+"]["wins"]
    many_b = bands["6-9"]["bids"] + bands["10+"]["bids"]
    return {
        "few": {"wins": few_w, "bids": few_b, "rate": few_w / few_b if few_b else None},
        "crowded": {"wins": many_w, "bids": many_b, "rate": many_w / many_b if many_b else None},
    }


def angles(f: dict) -> list[dict]:
    """Sales angles supported by a lead's facts, strongest first.

    `f` keys: per_year, avg_per_year, loss_rate, avg_loss, lost_per_year,
    few_rate, avg_few, crowded_rate, avg_crowded, crowded_bids, recent
    (bids, rate) for the current year, earlier (bids, rate) before it, and
    `now` (None, or expected_bidders, crowded, buyer_bids, buyer_wins).
    """
    out = []
    now = f.get("now")
    crowded_rate = f["crowded_rate"]
    if (
        now
        and now["crowded"]
        and f["crowded_bids"] >= 5
        and crowded_rate is not None
        and crowded_rate < f["avg_crowded"]
    ):
        out.append(
            {
                "key": "long_shot",
                "title": "Long shot ahead",
                "text": f"~{round(now['expected_bidders'])} bids expected; they win "
                f"{crowded_rate:.0%} of those. Offer a bid/no-bid check before pricing.",
            }
        )
    if now and now["buyer_bids"] >= 3 and now["buyer_wins"] * 4 <= now["buyer_bids"]:
        out.append(
            {
                "key": "known_buyer",
                "title": "Known buyer, few wins",
                "text": f"{now['buyer_bids']} bids for this buyer, {now['buyer_wins']} won. "
                "Offer to bring what this buyer asked for before into the new bid.",
            }
        )
    if now and not now["crowded"] and f["few_rate"] is not None and f["few_rate"] >= f["avg_few"]:
        out.append(
            {
                "key": "good_odds",
                "title": "Good odds ahead",
                "text": f"~{max(2, round(now['expected_bidders']))} bids expected; they win "
                f"{f['few_rate']:.0%} of those. Offer a risk and contract check so the win pays.",
            }
        )
    rec, ear = f["recent"], f["earlier"]
    if rec["bids"] >= 5 and ear["bids"] >= 5 and rec["rate"] <= ear["rate"] - 0.10:
        out.append(
            {
                "key": "winning_less",
                "title": "Winning less this year",
                "text": f"Won {rec['rate']:.0%} of {rec['bids']} bids this year, down from "
                f"{ear['rate']:.0%} before. Offer to screen tenders before pricing.",
            }
        )
    if f["loss_rate"] >= f["avg_loss"] + 0.05:
        out.append(
            {
                "key": "many_lost",
                "title": "Many lost bids",
                "text": f"About {f['lost_per_year']:.0f} lost bids a year. Offer to screen "
                "tenders before pricing.",
            }
        )
    if f["per_year"] >= 3 * f["avg_per_year"]:
        out.append(
            {
                "key": "high_volume",
                "title": "High volume",
                "text": f"{f['per_year']:.0f} tenders a year: reading time caps how many they "
                "can price. Offer to read them first.",
            }
        )
    return out


def class_of(per_year: float, avg_per_year: float, found: list[dict]) -> str:
    if per_year < STRONG_VOLUME * avg_per_year or not found:
        return "cold"
    if found and found[0]["key"] in TIED_TO_TENDER:
        return "hot"
    return "warm"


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


def sort_key(lead: dict) -> tuple:
    """Order within the list: class, then strongest angle, then bidding chance,
    then lost bids a year."""
    order = {"hot": 0, "warm": 1, "cold": 2}
    first = lead["angles"][0]["key"] if lead["angles"] else None
    rank = ANGLE_ORDER.index(first) if first in ANGLE_ORDER else len(ANGLE_ORDER)
    chance = (lead.get("now") or {}).get("chance", 0.0)
    return (order[lead["class"]], rank, -chance, -lead["lost_per_year"])
