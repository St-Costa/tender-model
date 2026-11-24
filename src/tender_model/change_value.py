"""Modification value semantics (step 0/5 finding).

The search-API value field of a modification mixes three things:
- the change (delta): mod << original (ratios 0.003-0.42 measured);
- a stale copy of the original total (ratio exactly 1.000, 62% of 2025 pairs);
- rarely the new total (ratio just above 1, e.g. 1.018).

Growth = change / original is computable only for the delta case. Copies
carry no price information (the real amount, if any, is in the freetext);
new totals give growth = ratio - 1.
"""

from __future__ import annotations


def classify_mod_value(mod_value: float | None, orig_value: float | None) -> str:
    """change | copy | new_total | unknown.

    copy: exact match (stale re-entry of the contract value).
    new_total: mod above the original but within +50% (a total cannot
      shrink for additional works, and +50% caps EU modification rules).
    change: mod strictly below the original.
    """
    if mod_value is None or orig_value is None or orig_value <= 1.0 or mod_value <= 1.0:
        return "unknown"
    if mod_value == orig_value:
        return "copy"
    if mod_value < orig_value:
        return "change"
    if mod_value <= 1.5 * orig_value:
        return "new_total"
    return "change"


def contract_growth(mod_value: float, orig_value: float) -> float | None:
    """Growth factor (change / original), or None when not computable."""
    kind = classify_mod_value(mod_value, orig_value)
    if kind == "change":
        return mod_value / orig_value
    if kind == "new_total":
        return (mod_value - orig_value) / orig_value
    return None
