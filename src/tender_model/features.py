"""Tender features x_ia for the bid-win model (primary spec, v2).

theta_ia = theta_i + beta . x_ia. Every feature is firm x tender (known
before bidding); pure tender-level constants cancel in the softmax.

v2 changes (evidence-driven, see docs/model/results-1-2-3.md):
- home_nuts3 (binary) -> dist_nuts (ordered 0/1/2/3 on the NUTS hierarchy;
  missing -> 2). Proxy for SCB-workplace distance until the SCB +
  Lantmäteriet APIs are wired (needs keys, documented in research notes).
- size_fit and firm_size dropped: rejected by sign/collinearity.
- mervarde: Trafikverket x non-price criterion. Trafikverket awards quality
  as absolute monetary deductions ("mervärden", up to ~50%), not weighted
  scores, so price-only interactions model the wrong mechanism.
- opp_size: mean size_z of the other bidders (Maskin–Riley: weak bidders
  shade less against strong opponents; size_z proxies strength ex-ante).

Firm profiles are built on TRAIN tenders only and frozen.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass


def cpv4(cpv: str | None) -> str | None:
    return cpv[:4] if cpv and len(cpv) >= 4 else None


def nuts_dist(tender_nuts: str | None, firm_nuts: str | None) -> float:
    """Ordered NUTS distance: 0 same NUTS3, 1 same NUTS2, 2 same NUTS1, 3 else."""
    if not tender_nuts or not firm_nuts:
        return 2.0
    if tender_nuts == firm_nuts:
        return 0.0
    if tender_nuts[:4] == firm_nuts[:4]:
        return 1.0
    if tender_nuts[:3] == firm_nuts[:3]:
        return 2.0
    return 3.0


@dataclass
class FirmProfile:
    modal_cpv4: str | None
    modal_nuts: str | None
    median_log_value: float | None
    size_z: float
    buyer_counts: dict[str, int]


def build_profiles(train_records: list[dict]) -> dict[str, FirmProfile]:
    """Build one profile per firm from training records.

    Record shape: {tenderers, winner, cpv, nuts, buyer, value}.
    """
    by_firm: dict[str, list[dict]] = {}
    for r in train_records:
        for f in r["tenderers"]:
            by_firm.setdefault(f, []).append(r)
    medians: dict[str, float | None] = {}
    for firm, rs in by_firm.items():
        lvs = sorted(math.log(r["value"]) for r in rs if r.get("value") and r["value"] > 0)
        medians[firm] = lvs[len(lvs) // 2] if lvs else None
    present = [v for v in medians.values() if v is not None]
    gmean = sum(present) / len(present) if present else 0.0
    gvar = sum((v - gmean) ** 2 for v in present) / len(present) if present else 1.0
    gsd = math.sqrt(gvar) or 1.0
    profiles = {}
    for firm, rs in by_firm.items():
        cpvs = [c for c in (cpv4(r.get("cpv")) for r in rs) if c]
        nutss = [r.get("nuts") for r in rs if r.get("nuts")]
        med = medians[firm]
        profiles[firm] = FirmProfile(
            modal_cpv4=Counter(cpvs).most_common(1)[0][0] if cpvs else None,
            modal_nuts=Counter(nutss).most_common(1)[0][0] if nutss else None,
            median_log_value=med,
            size_z=(med - gmean) / gsd if med is not None else 0.0,
            buyer_counts=dict(Counter(r["buyer"] for r in rs if r.get("buyer"))),
        )
    return profiles


def featurize(tender: dict, firm: str, profiles: dict[str, FirmProfile]) -> list[float]:
    """Feature vector for (firm, tender). Fixed order, see FEATURE_NAMES."""
    p = profiles.get(firm)
    cpv_hit = 1.0 if (p and p.modal_cpv4 and cpv4(tender.get("cpv")) == p.modal_cpv4) else 0.0
    dist = nuts_dist(tender.get("nuts"), p.modal_nuts if p else None)
    buyer = 0.0
    if p and tender.get("buyer"):
        buyer = math.log1p(p.buyer_counts.get(tender["buyer"], 0))
    merv = 0.0
    if "trafikverket" in str(tender.get("buyer") or "").lower():
        if tender.get("criterion") in ("quality", "cost"):
            merv = 1.0
    opp = 0.0
    others = [f for f in tender.get("tenderers", []) if f != firm]
    if others:
        opp = sum(profiles[f].size_z if f in profiles else 0.0 for f in others) / len(others)
    return [cpv_hit, dist, buyer, merv, opp]


FEATURE_NAMES = ["cpv_fit", "dist_nuts", "buyer_hist", "mervarde", "opp_size"]
