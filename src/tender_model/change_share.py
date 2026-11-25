"""Share of a contractor's contracts that got a change order (step 8).

Unit: one award notice with a single winning firm. Both sides use it, so
the share is a proportion of the same set:

- denominator: award notices the firm won alone, counted once per notice
  however many lots it won (eForms lists the winner once per lot);
- numerator: those same notices that a modification links to. A modified
  contract outside the firm's denominator is dropped, so the share can
  never exceed 1 and never mixes units.

Notices with several winning firms are left out on both sides: a
modification on them cannot be attributed to one firm.

Buyers differ far more than firms in whether they publish modifications
(Deutsche Bahn awards are modified several times as often as others; rates
in change_orders.json, "group_rates"), so each firm is compared with the
share expected from its own buyers: for every award, the modified share of
that buyer's other awards (the firm's own left out, so a firm that
dominates a buyer cannot explain itself), pulled toward the buyer group's
rate with the weight of BUYER_PRIOR awards so small buyers do not get
extreme rates. The group-only expectation (Deutsche Bahn / other) is kept
as "expected_group" for comparison.

Verdict: a binomial test of the firm's count against its expected share,
for firms with at least MIN_AWARDS contracts, with the Benjamini-Hochberg
procedure over all those firms (false discovery rate FDR). Contracts move
in clusters (lots of one project, call-offs of one framework), so counts
vary more than a binomial allows; the dispersion phi is estimated from the
firms themselves (Pearson statistic) and the test uses k/phi of n/phi
(quasi-binomial). A firm with 0 of 255 at an expected 0.7% (17% likely by
chance) is never called "below". The interval shown is the exact
(Clopper-Pearson) 95% interval of the raw share.
"""

from __future__ import annotations

from scipy.special import betainc
from scipy.stats import beta

MIN_AWARDS = 20
FDR = 0.05
BUYER_PRIOR = 20.0  # a buyer's rate starts from its group's with this many awards


def canon_pub(pub: str | None) -> str | None:
    """Canonical publication number: bulk packs pad (000082-2022), the search
    API does not (82-2022)."""
    if not pub or "-" not in pub:
        return None
    num, year = pub.rsplit("-", 1)
    return f"{int(num):d}-{year}" if num.isdigit() else pub


def sole_winner(heads: list[tuple[str, bool]]) -> str | None:
    """The firm key when a notice has exactly one distinct winning firm.

    heads: (company key, is consortium) for every winner entry, lots
    included. Consortia are their own entity but are not ranked.
    """
    keys = {k for k, _ in heads}
    if len(keys) != 1:
        return None
    key = next(iter(keys))
    return None if any(c for k, c in heads if k == key) else key


def group_rates(
    awarded: dict[str, set[str]], kept: dict[str, set[str]], group: dict[str, str]
) -> dict[str, float]:
    """Share modified per buyer group, over all firms' awards."""
    n: dict[str, int] = {}
    k: dict[str, int] = {}
    for key, pubs in awarded.items():
        for p in pubs:
            g = group.get(p, "other")
            n[g] = n.get(g, 0) + 1
            k[g] = k.get(g, 0) + (p in kept[key])
    return {g: k[g] / n[g] for g in n}


def exact_interval(k: int, n: int) -> tuple[float, float]:
    """Clopper-Pearson 95% interval for k of n."""
    lo = 0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k))
    return lo, hi


def two_sided_p(k: float, n: float, p: float, phi: float = 1.0) -> float:
    """Binomial test doubling the smaller tail; with phi > 1 the counts are
    deflated to k/phi of n/phi (quasi-binomial). Tails use the regularised
    incomplete beta, which equals the binomial tail at integer counts."""
    k, n = k / phi, n / phi
    if p <= 0.0:
        return 1.0 if k == 0 else 0.0
    if p >= 1.0:
        return 1.0 if k >= n else 0.0
    upper = 1.0 if k <= 0 else float(betainc(k, n - k + 1, p))
    lower = 1.0 if k >= n else float(betainc(n - k, k + 1, 1 - p))
    return min(1.0, 2 * min(upper, lower))


def dispersion(obs: list[tuple[int, int, float]]) -> float:
    """Pearson dispersion of (k, n, expected share) over firms, at least 1."""
    terms = [(k - n * e) ** 2 / (n * e * (1 - e)) for k, n, e in obs if 0 < e < 1 and n > 0]
    if len(terms) < 2:
        return 1.0
    return max(1.0, sum(terms) / (len(terms) - 1))


def bh_reject(pvalues: dict[str, float], fdr: float = FDR) -> set[str]:
    """Benjamini-Hochberg: the keys whose test is rejected at this FDR."""
    ranked = sorted(pvalues.items(), key=lambda x: x[1])
    m = len(ranked)
    cut = 0
    for i, (_, p) in enumerate(ranked, start=1):
        if p <= fdr * i / m:
            cut = i
    return {k for k, _ in ranked[:cut]}


def buyer_expected(
    awarded: dict[str, set[str]],
    kept: dict[str, set[str]],
    group: dict[str, str],
    buyer: dict[str, str],
    rates: dict[str, float],
    prior: float = BUYER_PRIOR,
    leave_out: bool = True,
) -> dict[str, float]:
    """Expected share per firm from its buyers, the firm's own awards left
    out of each buyer's rate (leave_out=False only as a sensitivity check)."""
    n_b: dict[str, int] = {}
    k_b: dict[str, int] = {}
    for key, pubs in awarded.items():
        for p in pubs:
            b = buyer.get(p, "?")
            n_b[b] = n_b.get(b, 0) + 1
            k_b[b] = k_b.get(b, 0) + (p in kept[key])
    out = {}
    for key, pubs in awarded.items():
        own_n: dict[str, int] = {}
        own_k: dict[str, int] = {}
        for p in pubs:
            b = buyer.get(p, "?")
            own_n[b] = own_n.get(b, 0) + leave_out
            own_k[b] = own_k.get(b, 0) + (leave_out and p in kept[key])
        total = 0.0
        for p in pubs:
            b = buyer.get(p, "?")
            r_g = rates[group.get(p, "other")]
            total += (k_b[b] - own_k[b] + prior * r_g) / (n_b[b] - own_n[b] + prior)
        out[key] = total / len(pubs)
    return out


def share_table(
    awarded: dict[str, set[str]],
    modified: dict[str, set[str]],
    group: dict[str, str] | None = None,
    min_awards: int = MIN_AWARDS,
    buyer: dict[str, str] | None = None,
    leave_out: bool = True,
) -> tuple[dict, list[dict], int]:
    """Share modified per firm against the share expected from its buyers
    (group: publication -> buyer group, missing = "other"; buyer:
    publication -> buyer key; without it, groups only).

    Returns (summary, rows, dropped) where dropped counts modified contracts
    that are not in the firm's denominator.
    """
    group = group or {}
    kept = {k: modified.get(k, set()) & pubs for k, pubs in awarded.items()}
    rates = group_rates(awarded, kept, group)
    dropped = sum(len(v) for v in modified.values()) - sum(len(v) for v in kept.values())
    tot_k = sum(len(v) for v in kept.values())
    tot_n = sum(len(v) for v in awarded.values())
    by_buyer = (
        buyer_expected(awarded, kept, group, buyer, rates, leave_out=leave_out) if buyer else None
    )
    expect: dict[str, tuple[float, float]] = {}
    for key, pubs in awarded.items():
        e_group = sum(rates[group.get(p, "other")] for p in pubs) / len(pubs)
        expect[key] = (by_buyer[key] if by_buyer else e_group, e_group)
    tested = [k for k, p in awarded.items() if len(p) >= min_awards]
    phi = dispersion([(len(kept[k]), len(awarded[k]), expect[k][0]) for k in tested])
    rows = []
    pvalues = {}
    for key, pubs in awarded.items():
        n, k = len(pubs), len(kept[key])
        expected, expected_group = expect[key]
        lo, hi = exact_interval(k, n)
        if n >= min_awards:
            pvalues[key] = two_sided_p(k, n, expected, phi)
        rows.append(
            {
                "key": key,
                "awarded": n,
                "modified": k,
                "share_raw": round(k / n, 4),
                "ci95": [round(lo, 4), round(hi, 4)],
                "expected": round(expected, 4),
                "expected_group": round(expected_group, 4),
                "p_value": round(pvalues[key], 6) if key in pvalues else None,
                "group_shares": {
                    g: round(sum(group.get(p, "other") == g for p in pubs) / n, 3)
                    for g in sorted(rates)
                },
            }
        )
    rejected = bh_reject(pvalues)
    for r in rows:
        if r["key"] not in pvalues:
            r["verdict"] = "too_few"
        elif r["key"] in rejected:
            r["verdict"] = "above" if r["share_raw"] > r["expected"] else "below"
        else:
            r["verdict"] = "as_expected"
    rows.sort(key=lambda r: (-r["modified"], -r["share_raw"]))
    summary = {
        "mean": round(tot_k / tot_n, 5) if tot_n else 0.0,
        "group_rates": {g: round(r, 5) for g, r in sorted(rates.items())},
        "min_awards": min_awards,
        "firms_tested": len(pvalues),
        "fdr": FDR,
        "dispersion": round(phi, 3),
        "expectation": "buyer" if buyer else "group",
    }
    return summary, rows, dropped
