"""German contractors likely to handle change orders soon (lead classes).

The share analysis (change_share) found that whether a contract gets
published change orders depends on the buyer, not the contractor. So a
forecast needs only the buyer:

- buyer rate: share of the buyer's MATURE contracts (awarded in the first
  years of the window, so they had time to change) that got a change
  order, pulled toward its group's rate with the weight of PRIOR awards;
- expected changes for a contractor: the sum of buyer rates over its OPEN
  contracts (awarded in the last years of the window);
- lead class, the same idea as the Swedish call list: hot = change orders
  already arriving (published in the latest year) and more expected on
  open contracts; warm = one of the two; cold = neither.
"""

from __future__ import annotations

PRIOR = 20.0
TOP_CONTRACTS = 5  # open contracts listed per lead
HOT_EXPECTED = 1.0  # at least one open contract expected to change


def buyer_rates(
    awards: dict[str, tuple[str, str, str]],
    reached: set[str],
    mature_years: set[str],
    prior: float = PRIOR,
) -> tuple[dict[str, float], dict[str, float], dict[str, int]]:
    """awards: pub -> (year, buyer key, group). Returns (rate per buyer,
    rate per group, mature awards per buyer), over mature awards only."""
    n_b: dict[str, int] = {}
    k_b: dict[str, int] = {}
    n_g: dict[str, int] = {}
    k_g: dict[str, int] = {}
    group_of: dict[str, str] = {}
    for pub, (year, buyer, group) in awards.items():
        group_of[buyer] = group
        if year not in mature_years:
            continue
        hit = pub in reached
        n_b[buyer] = n_b.get(buyer, 0) + 1
        k_b[buyer] = k_b.get(buyer, 0) + hit
        n_g[group] = n_g.get(group, 0) + 1
        k_g[group] = k_g.get(group, 0) + hit
    g_rate = {g: k_g[g] / n_g[g] for g in n_g}
    rates = {
        b: (k_b.get(b, 0) + prior * g_rate.get(g, 0.0)) / (n_b.get(b, 0) + prior)
        for b, g in group_of.items()
    }
    return rates, g_rate, n_b


def lead_class(recent_changes: int, expected: float) -> str:
    """hot | warm | cold, from change orders in the latest year and
    expected changes on open contracts."""
    now = recent_changes > 0
    coming = expected >= HOT_EXPECTED
    if now and coming:
        return "hot"
    if now or coming:
        return "warm"
    return "cold"


def contractor_leads(
    awarded: dict[str, set[str]],
    awards: dict[str, tuple[str, str, str]],
    rates: dict[str, float],
    open_years: set[str],
    recent: dict[str, int],
) -> list[dict]:
    """One row per contractor with open contracts or recent change orders:
    open contracts, expected changes on them, recent change orders, class,
    the buyer behind most of the expected changes, and the open contracts
    most likely to change (highest buyer rate, then most recent)."""
    rows = []
    for key in set(awarded) | set(recent):
        open_pubs = [p for p in awarded.get(key, ()) if awards[p][0] in open_years]
        per_buyer: dict[str, float] = {}
        for p in open_pubs:
            b = awards[p][1]
            per_buyer[b] = per_buyer.get(b, 0.0) + rates.get(b, 0.0)
        expected = sum(per_buyer.values())
        likely = sorted(open_pubs, key=lambda p: (-rates.get(awards[p][1], 0.0), pub_order(p)))
        r = recent.get(key, 0)
        if not open_pubs and not r:
            continue
        rows.append(
            {
                "key": key,
                "open_contracts": len(open_pubs),
                "expected": round(expected, 2),
                "recent_changes": r,
                "class": lead_class(r, expected),
                "main_buyer": max(per_buyer, key=per_buyer.get) if per_buyer else None,
                "contracts": [
                    {
                        "pub": p,
                        "buyer": awards[p][1],
                        "rate": round(rates.get(awards[p][1], 0.0), 4),
                    }
                    for p in likely[:TOP_CONTRACTS]
                ],
            }
        )
    order = {"hot": 0, "warm": 1, "cold": 2}
    rows.sort(key=lambda x: (order[x["class"]], -x["expected"], -x["recent_changes"]))
    return rows


def pub_order(pub: str) -> tuple[int, int]:
    """Most recent publication first: later year, then higher number."""
    num, year = pub.split("-")
    return (-int(year), -int(num))
