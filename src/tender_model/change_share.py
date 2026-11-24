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
share expected from its own buyer mix (indirect standardisation over buyer
groups). The raw share is mostly the buyer mix; observed against expected
is the firm-level signal.

Verdict: an exact binomial test of the firm's count against its expected
share, for firms with at least MIN_AWARDS contracts, with the
Benjamini-Hochberg procedure over all those firms (false discovery rate
FDR). Hundreds of firms are compared, so some would look unusual by chance
alone; a firm with 0 of 255 at an expected 0.7% (17% likely by chance) is
not called "below". The interval shown is the exact (Clopper-Pearson) 95%
interval of the raw share.
"""

from __future__ import annotations

from scipy.stats import beta, binom

MIN_AWARDS = 20
FDR = 0.05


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


def two_sided_p(k: int, n: int, p: float) -> float:
    """Exact binomial test, doubling the smaller tail."""
    upper = float(binom.sf(k - 1, n, p))
    lower = float(binom.cdf(k, n, p))
    return min(1.0, 2 * min(upper, lower))


def bh_reject(pvalues: dict[str, float], fdr: float = FDR) -> set[str]:
    """Benjamini-Hochberg: the keys whose test is rejected at this FDR."""
    ranked = sorted(pvalues.items(), key=lambda x: x[1])
    m = len(ranked)
    cut = 0
    for i, (_, p) in enumerate(ranked, start=1):
        if p <= fdr * i / m:
            cut = i
    return {k for k, _ in ranked[:cut]}


def share_table(
    awarded: dict[str, set[str]],
    modified: dict[str, set[str]],
    group: dict[str, str] | None = None,
    min_awards: int = MIN_AWARDS,
) -> tuple[dict, list[dict], int]:
    """Share modified per firm against the share expected from its buyer
    groups (group: publication -> group; missing = "other").

    Returns (summary, rows, dropped) where dropped counts modified contracts
    that are not in the firm's denominator.
    """
    group = group or {}
    kept = {k: modified.get(k, set()) & pubs for k, pubs in awarded.items()}
    rates = group_rates(awarded, kept, group)
    dropped = sum(len(v) for v in modified.values()) - sum(len(v) for v in kept.values())
    tot_k = sum(len(v) for v in kept.values())
    tot_n = sum(len(v) for v in awarded.values())
    rows = []
    pvalues = {}
    for key, pubs in awarded.items():
        n, k = len(pubs), len(kept[key])
        expected = sum(rates[group.get(p, "other")] for p in pubs) / n
        lo, hi = exact_interval(k, n)
        if n >= min_awards:
            pvalues[key] = two_sided_p(k, n, expected)
        rows.append(
            {
                "key": key,
                "awarded": n,
                "modified": k,
                "share_raw": round(k / n, 4),
                "ci95": [round(lo, 4), round(hi, 4)],
                "expected": round(expected, 4),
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
    }
    return summary, rows, dropped
