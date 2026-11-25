"""Rules of the lead list: sales angles and lead classes.

A lead is a contractor that prices many public tenders. Each lead gets the
sales angles its own numbers support (`angles`), strongest first, and a
class (`class_of`):

- hot: a strong lead with a reason that expires and is reliable: a
  win announced in the last 60 days, or a long shot / known buyer on a new
  tender they bid on with a 20%+ chance;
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

# Construction groups with national coverage: one account per group on the lead list.
NATIONAL_GROUPS = ("skanska", "ncc", "peab", "veidekke", "jm", "svevia")
# Company filter: mid-sized and large contractors, read as a median value of
# 50 MSEK or more over the tenders the account bid on (TED has no headcount or
# turnover; the median keeps one framework ceiling from deciding).
MIN_MEDIAN_VALUE = 50e6
# Long shot: six or more bids (1/n below c/M at the base scenario).
CROWDED = 6
# A new tender is a reason to call when the chance the lead bids is 10%+.
WARM = 0.10
# A tender angle makes a lead hot only when they bid on such a tender with 20%+.
HOT_CHANCE = 0.20
# A strong lead prices at least 1.5 times the average number of tenders a year
# (about 8 a year) and has at least one angle.
STRONG_VOLUME = 1.5
# Angles that make a strong lead hot: a tender this week where they are likely
# to lose, or a buyer they keep losing with. "Good odds" stays warm.
TIED_TO_TENDER = {"long_shot", "known_buyer", "just_won"}  # preferred when picking the tender
# A win announced this recently (award notice published): they are buying subcontracts now.
JUST_WON_DAYS = 60
# A win rate counts as above or below the average only beyond 3 points,
# the same tolerance as the colours on the page.
RATE_MARGIN = 0.03
BUSY_YEAR_WINS = 5
# CPV 455: hire of construction machinery with operator. Inside division 45,
# but an equipment rental, not a construction contract a lead would price.
EQUIPMENT_HIRE_CPV = "455"

# Strength of each angle, for ordering leads within a class.
ANGLE_ORDER = [
    "long_shot",
    "known_buyer",
    "just_won",
    "good_odds",
    "winning_less",
    "busy_year",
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
    earlier ({bids, wins, rate}), last_win (None, or date_text, days_ago,
    url), and `now` (None, or expected_bidders, crowded,
    buyer_bids, buyer_wins).

    The tender angle is symmetric so that no combination is left out: at the
    forecast level of crowding (6+ bids or fewer), a win rate more than 3
    points below the average is a long shot, more than 3 points above it
    good odds, and about average gives no tender angle. It needs 5+ earlier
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
            if rate < avg - RATE_MARGIN:
                out.append(
                    {
                        "key": "long_shot",
                        "title": "Long shot ahead",
                        "fact": fact,
                        "offer": "Offer a bid/no-bid report before they price it.",
                    }
                )
            elif rate > avg + RATE_MARGIN:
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
                    "offer": "Offer to check the new bid against this buyer's past requirements.",
                }
            )
    win = f.get("last_win")
    if win and win["days_ago"] <= JUST_WON_DAYS:
        out.append(
            {
                "key": "just_won",
                "title": "Just won",
                "fact": f"Won a contract, announced {win['date_text']}.",
                "url": win.get("url"),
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
                f"({ear['wins']}/{ear['bids']} in '24-'25).",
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


def class_of(
    per_year: float, avg_per_year: float, found: list[dict], chance: float | None = None
) -> str:
    """Hot: a strong lead with a reason to call that expires and is reliable:
    win announced in the last 60 days, or a long shot / known buyer on a new
    tender they bid on with a 20%+ chance. Warm: a strong lead with any other
    angle. Cold: fewer than 1.5x the average tenders a year, or no angle."""
    if per_year < STRONG_VOLUME * avg_per_year or not found:
        return "cold"
    keys = {a["key"] for a in found}
    if "just_won" in keys:
        return "hot"
    if keys & {"long_shot", "known_buyer"} and (chance or 0) >= HOT_CHANCE:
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
    """A count against the average, as a multiple: "15x", "2.2x", "0.6x", or "~" near 1."""
    r = value / avg
    if abs(r - 1) < 0.10:
        return "~"
    return f"{r:.0f}×" if r >= 10 else f"{r:.1f}×"


def urgency_days(deadline_days: int | None, won_days_ago: int | None, keys: set[str]) -> int | None:
    """Days left to act: to the tender deadline, or to the end of the 60 days after
    a win; the sooner of the two that apply. None when neither applies."""
    options = []
    if deadline_days is not None and keys & {"long_shot", "known_buyer", "good_odds"}:
        options.append(deadline_days)
    if won_days_ago is not None and "just_won" in keys:
        options.append(JUST_WON_DAYS - won_days_ago)
    return min(options) if options else None


def sort_key(lead: dict) -> tuple:
    """Order within the list: hot by urgency (fewest days left first; none last),
    warm and cold by lost bids a year (most first)."""
    order = {"hot": 0, "warm": 1, "cold": 2}
    if lead["class"] == "hot":
        days = lead.get("urgency_days")
        return (0, days is None, days if days is not None else 0, -lead["lost_per_year"])
    return (order[lead["class"]], False, 0, -lead["lost_per_year"])


def group_accounts(bid_counts: dict[str, int], key) -> dict[str, str]:
    """Map each legal entity of a national group to its group's account.

    The account is the entity with the most bids (ties: first by name);
    `key` gives an entity's group key. Other companies are not in the map.
    """
    members: dict[str, list[str]] = {}
    for firm in bid_counts:
        if key(firm) in NATIONAL_GROUPS:
            members.setdefault(key(firm), []).append(firm)
    out = {}
    for firms in members.values():
        head = min(firms, key=lambda f: (-bid_counts[f], f))
        out |= {f: head for f in firms}
    return out


def large_enough(values: list[float | None]) -> bool:
    """Median value of the tenders bid on is MIN_MEDIAN_VALUE or more (no values: no)."""
    known = sorted(v for v in values if v)
    if not known:
        return False
    n = len(known)
    median = known[n // 2] if n % 2 else (known[n // 2 - 1] + known[n // 2]) / 2
    return median >= MIN_MEDIAN_VALUE


def works_contract(cpv: str | None) -> bool:
    """Main CPV is construction work (division 45) and not equipment hire (455)."""
    c = cpv or ""
    return c.startswith("45") and not c.startswith(EQUIPMENT_HIRE_CPV)
