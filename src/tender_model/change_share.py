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

Shrinkage: Beta prior centred on the firm's expected share with the weight
of PRIOR_STRENGTH awards, so a firm with few awards is assumed to behave
like its buyers until the data say otherwise. The verdict is "above" or
"below" only when the 95% interval excludes the expected share.
"""

from __future__ import annotations

from scipy.stats import beta

PRIOR_STRENGTH = 10.0  # the prior counts as this many awards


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


def share_table(
    awarded: dict[str, set[str]],
    modified: dict[str, set[str]],
    group: dict[str, str] | None = None,
    strength: float = PRIOR_STRENGTH,
) -> tuple[dict, list[dict], int]:
    """Share modified per firm against the share expected from its buyer
    groups (group: publication -> group; missing = "other").

    Returns (prior, rows, dropped) where dropped counts modified contracts
    that are not in the firm's denominator.
    """
    group = group or {}
    kept = {k: modified.get(k, set()) & pubs for k, pubs in awarded.items()}
    rates = group_rates(awarded, kept, group)
    dropped = sum(len(v) for v in modified.values()) - sum(len(v) for v in kept.values())
    tot_k = sum(len(v) for v in kept.values())
    tot_n = sum(len(v) for v in awarded.values())
    mean = tot_k / tot_n if tot_n else 0.0
    rows = []
    for key, pubs in awarded.items():
        n, k = len(pubs), len(kept[key])
        expected = sum(rates[group.get(p, "other")] for p in pubs) / n
        e = min(max(expected, 1e-4), 1 - 1e-4)
        a, b = e * strength, (1 - e) * strength
        lo, hi = beta.ppf([0.025, 0.975], a + k, b + n - k)
        verdict = "above" if lo > expected else "below" if hi < expected else "as_expected"
        rows.append(
            {
                "key": key,
                "awarded": n,
                "modified": k,
                "share_raw": round(k / n, 4),
                "share_shrunk": round((a + k) / (a + b + n), 4),
                "ci95": [round(float(lo), 4), round(float(hi), 4)],
                "expected": round(expected, 4),
                "verdict": verdict,
                "group_shares": {
                    g: round(sum(group.get(p, "other") == g for p in pubs) / n, 3)
                    for g in sorted(rates)
                },
            }
        )
    rows.sort(key=lambda r: (-r["modified"], -r["share_shrunk"]))
    prior = {
        "strength": strength,
        "mean": round(mean, 5),
        "group_rates": {g: round(r, 5) for g, r in sorted(rates.items())},
    }
    return prior, rows, dropped
