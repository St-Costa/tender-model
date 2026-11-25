"""German contractors likely to handle change orders soon (lead classes).

The share analysis (change_share) found that whether a contract gets
published change orders depends on the buyer, not the contractor. So a
forecast needs only the buyer:

- buyer rate: share of the buyer's MATURE contracts (awarded in the first
  years of the window, so they had time to change) that got a change
  order, pulled toward its group's rate with the weight of PRIOR awards;
- expected changes for a contractor: the sum of buyer rates over its OPEN
  contracts (awarded in the last years of the window and not yet ended:
  a finished contract gets no more change orders);
- listed contracts: those with a high-change buyer (HIGH_RATE) first, most
  recent award first; rates differ by a few points among Deutsche Bahn
  units, so ordering by rate would put old contracts on top;
- lead class, the same idea as the Swedish call list: hot = change orders
  already arriving (published in the latest year) and more expected on
  open contracts; warm = one of the two; cold = neither.
"""

from __future__ import annotations

PRIOR = 20.0
TOP_CONTRACTS = 5  # open contracts listed per lead
HIGH_RATE = 0.20  # a buyer that changes at least one contract in five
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
    dates: dict[str, dict] | None = None,
    as_of: str | None = None,
) -> list[dict]:
    """One row per contractor with open contracts or recent change orders:
    open contracts, expected changes on them, recent change orders, class,
    the buyer behind most of the expected changes, and the open contracts
    most likely to change (highest buyer rate, then most recent)."""
    dates = dates or {}

    def running(p: str) -> bool:
        end = dates.get(p, {}).get("end")
        return not (as_of and end and end < as_of)

    def signed(p: str) -> str:
        # The award decision, always in the past; the contract's start date
        # can be a planned date months ahead.
        d = dates.get(p, {})
        return d.get("decided") or d.get("start") or ""

    rows = []
    for key in set(awarded) | set(recent):
        open_pubs = [p for p in awarded.get(key, ()) if awards[p][0] in open_years and running(p)]
        per_buyer: dict[str, float] = {}
        for p in open_pubs:
            b = awards[p][1]
            per_buyer[b] = per_buyer.get(b, 0.0) + rates.get(b, 0.0)
        expected = sum(per_buyer.values())
        likely = sorted(
            open_pubs,
            key=lambda p: (
                rates.get(awards[p][1], 0.0) < HIGH_RATE,
                -int(signed(p).replace("-", "") or 0),
                -rates.get(awards[p][1], 0.0),
            ),
        )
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
                        "group": awards[p][2],
                        "rate": round(rates.get(awards[p][1], 0.0), 4),
                        "signed": signed(p) or None,
                        "end": dates.get(p, {}).get("end"),
                    }
                    for p in likely[:TOP_CONTRACTS]
                ],
            }
        )
    rows.sort(key=lead_order)
    return rows


def lead_order(r: dict) -> tuple:
    """Hot, then warm, then cold; within each, by change orders in the
    latest year (the problem they live now), then expected changes on open
    contracts. Ranking warm leads by the share of open contracts likely to
    change was tried: the top went to firms with two contracts (1 of 2), and
    nearly all warm leads (796 of 807 on 24 Nov 2026) are warm because they
    already handle change orders, not because of open contracts."""
    order = {"hot": 0, "warm": 1, "cold": 2}
    return (order[r["class"]], -r["recent_changes"], -r["expected"])


def lead_averages(rows: list[dict]) -> dict:
    """The average lead (hot and warm): change orders in the latest year and
    share of open contracts likely to change, to read a lead against."""
    leads = [r for r in rows if r["class"] in ("hot", "warm")]
    with_open = [r for r in leads if r["open_contracts"]]
    return {
        "recent_changes": round(sum(r["recent_changes"] for r in leads) / len(leads), 2)
        if leads
        else 0.0,
        "likely_share": round(
            sum(r["expected"] / r["open_contracts"] for r in with_open) / len(with_open), 4
        )
        if with_open
        else 0.0,
    }
