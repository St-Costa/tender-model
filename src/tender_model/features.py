"""Tender features x_ia for the bid-win model (layer 1, full version).

theta_ia = theta_i + beta . x_ia. Every feature is firm x tender (known
before bidding); pure tender-level constants cancel in the softmax and
belong to the participation model instead.

Features (all documented, all testable):
- cpv_fit: tender CPV4 matches the firm's modal CPV4 in training.
- home3: tender NUTS3 equals the firm's modal NUTS3.
- buyer_hist: log1p(past bids by this firm with this buyer, train only).
- size_fit: -|log(value) - firm median log value| (0 when value missing;
  larger = closer to the firm's usual size).

Firm profiles are built on TRAIN tenders only and frozen; test tenders
are featurized against those profiles (honest ex-ante).
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass


def cpv4(cpv: str | None) -> str | None:
    return cpv[:4] if cpv and len(cpv) >= 4 else None


@dataclass
class FirmProfile:
    modal_cpv4: str | None
    modal_nuts: str | None
    median_log_value: float | None
    buyer_counts: dict[str, int]


def build_profiles(train_records: list[dict]) -> dict[str, FirmProfile]:
    """Build one profile per firm from training records.

    Record shape: {tenderers, winner, cpv, nuts, buyer, value}.
    """
    by_firm: dict[str, list[dict]] = {}
    for r in train_records:
        for f in r["tenderers"]:
            by_firm.setdefault(f, []).append(r)
    profiles = {}
    for firm, rs in by_firm.items():
        cpvs = [cpv4(r.get("cpv")) for r in rs]
        cpvs = [c for c in cpvs if c]
        nutss = [r.get("nuts") for r in rs if r.get("nuts")]
        lvs = [math.log(r["value"]) for r in rs if r.get("value") and r["value"] > 0]
        buyers: dict[str, int] = dict(Counter(r["buyer"] for r in rs if r.get("buyer")))
        lvs_sorted = sorted(lvs)
        med = lvs_sorted[len(lvs_sorted) // 2] if lvs_sorted else None
        profiles[firm] = FirmProfile(
            modal_cpv4=Counter(cpvs).most_common(1)[0][0] if cpvs else None,
            modal_nuts=Counter(nutss).most_common(1)[0][0] if nutss else None,
            median_log_value=med,
            buyer_counts=buyers,
        )
    return profiles


def featurize(tender: dict, firm: str, profiles: dict[str, FirmProfile]) -> list[float]:
    """Feature vector for (firm, tender). Fixed order: [cpv, home, buyer, size]."""
    p = profiles.get(firm)
    cpv_hit = 1.0 if (p and p.modal_cpv4 and cpv4(tender.get("cpv")) == p.modal_cpv4) else 0.0
    home = (
        1.0
        if (p and p.modal_nuts and tender.get("nuts") and tender.get("nuts") == p.modal_nuts)
        else 0.0
    )
    buyer = 0.0
    if p and tender.get("buyer"):
        buyer = math.log1p(p.buyer_counts.get(tender["buyer"], 0))
    size = 0.0
    if p and p.median_log_value is not None and tender.get("value") and tender["value"] > 0:
        size = -abs(math.log(tender["value"]) - p.median_log_value)
    return [cpv_hit, home, buyer, size]


FEATURE_NAMES = ["cpv_fit", "home_nuts3", "buyer_hist", "size_fit"]
