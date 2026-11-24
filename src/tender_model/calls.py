"""Rules of the lead list: sales angles and lead classes.

A lead is a contractor that prices many public tenders. Each lead gets the
sales angles its own numbers support (`angles`), strongest first, and a
class (`class_of`):

- hot: a strong lead whose strongest angle is a long shot this week, a
  buyer they keep losing with, or a contract won in the last 60 days;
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
# Angles that make a strong lead hot: a tender this week where they are likely
# to lose, or a buyer they keep losing with. "Good odds" stays warm.
TIED_TO_TENDER = {"long_shot", "known_buyer", "just_won"}
# A win this recent means they are buying subcontracts now.
JUST_WON_DAYS = 60
BUSY_YEAR_WINS = 5
QUALITY_SHARE = 0.5
QUALITY_MIN_BIDS = 10
# Strength of each angle, for ordering leads within a class.
ANGLE_ORDER = [
    "long_shot",
    "known_buyer",
    "just_won",
    "good_odds",
    "winning_less",
    "busy_year",
    "quality_scored",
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

    Each angle has a title, a fact (from the data) and an offer (a capability
    Brickanta states on its site; sources in docs/model/results.md). `f` keys:
    per_year, avg_per_year, loss_rate, avg_loss, lost_per_year, few_rate,
    few_bids, avg_few, crowded_rate, crowded_bids, avg_crowded, recent and
    earlier ({bids, wins, rate}), last_win (None, or buyer, date, days_ago),
    quality_share, bids, and `now` (None, or expected_bidders, crowded,
    buyer_bids, buyer_wins).

    The tender angle is symmetric so that no combination is left out: at the
    forecast level of crowding (6+ bids or fewer), a win rate below the
    average is a long shot, at or above it good odds. It needs 5+ earlier
    bids at that level.
    """
    out = []
    now = f.get("now")
    if now:
        level = "crowded" if now["crowded"] else "few"
        rate, bids, avg = f[f"{level}_rate"], f[f"{level}_bids"], f[f"avg_{level}"]
        if rate is not None and bids >= 5:
            fact = (
                f"~{max(2, round(now['expected_bidders']))} bids expected with win rate {rate:.0%}."
            )
            if rate < avg:
                out.append(
                    {
                        "key": "long_shot",
                        "title": "Long shot ahead",
                        "fact": fact,
                        "offer": "Offer a bid/no-bid report before they price it.",
                    }
                )
            else:
                out.append(
                    {
                        "key": "good_odds",
                        "title": "Good odds ahead",
                        "fact": fact,
                        "offer": "Offer a contract check before signing, to protect margins.",
                    }
                )
        if now["buyer_bids"] >= 3 and now["buyer_wins"] * 4 <= now["buyer_bids"]:
            out.append(
                {
                    "key": "known_buyer",
                    "title": "Known buyer, few wins",
                    "fact": f"For this buyer: {now['buyer_wins']}/{now['buyer_bids']} bids won.",
                    "offer": "Offer to load their past bids for this buyer into Brickanta, "
                    "so what the buyer asked for before is checked in the new bid.",
                }
            )
    win = f.get("last_win")
    if win and win["days_ago"] <= JUST_WON_DAYS:
        out.append(
            {
                "key": "just_won",
                "title": "Just won",
                "fact": f"Won a contract with {win['buyer']} on {win['date_text']}.",
                "offer": "Offer subcontract packages drafted from the tender documents.",
            }
        )
    rec, ear = f["recent"], f["earlier"]
    if rec["bids"] >= 5 and ear["bids"] >= 5 and rec["rate"] <= ear["rate"] - 0.10:
        out.append(
            {
                "key": "winning_less",
                "title": "Winning less this year",
                "fact": f"Won {rec['wins']}/{rec['bids']} bids this year "
                f"(was {ear['wins']}/{ear['bids']} in 2024–25).",
                "offer": "Offer a drawings-vs-specs check, so errors don't reach the price.",
            }
        )
    if rec["wins"] >= BUSY_YEAR_WINS:
        out.append(
            {
                "key": "busy_year",
                "title": "Busy year",
                "fact": f"Won {rec['wins']} contracts this year.",
                "offer": "Offer change-order (ÄTA) tracking: agreed vs changed, with sources.",
            }
        )
    if f.get("bids", 0) >= QUALITY_MIN_BIDS and f.get("quality_share", 0) >= QUALITY_SHARE:
        out.append(
            {
                "key": "quality_scored",
                "title": "Quality-scored tenders",
                "fact": f"{f['quality_share']:.0%} of their tenders scored on quality.",
                "offer": "Offer requirement extraction: every requirement listed with its source.",
            }
        )
    if f["loss_rate"] >= f["avg_loss"] + 0.05:
        out.append(
            {
                "key": "many_lost",
                "title": "Many lost bids",
                "fact": f"~{f['lost_per_year']:.0f} lost bids a year.",
                "offer": "Offer a qualification check (requirements vs their references) "
                "before pricing.",
            }
        )
    if f["per_year"] >= 3 * f["avg_per_year"]:
        out.append(
            {
                "key": "high_volume",
                "title": "High volume",
                "fact": f"{f['per_year']:.0f} tenders a year.",
                "offer": "Offer to read each tender as it lands, so the team prices more.",
            }
        )
    order = {k: i for i, k in enumerate(ANGLE_ORDER)}
    return sorted(out, key=lambda x: order[x["key"]])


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
