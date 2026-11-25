"""Modification value semantics (step 0/5 finding).

The search-API value field of a modification mixes three things:
- the change (delta): mod << original (ratios 0.003-0.42 measured);
- a stale copy of the original total (ratio 1.000, sometimes off by a
  rounding of a few cents);
- rarely the new total (ratio just above 1, e.g. 1.018).

Growth = change / original is computable only for the change and new-total
cases. Copies carry no price information (the real amount, if any, is in
the freetext).

Plausibility cap: German procurement law (§ 132 GWB, Art. 72 of Directive
2014/24/EU) limits each modification for additional works or unforeseen
circumstances to 50% of the original value. A ratio implying more than that
is almost always a different lot's value or a data-entry error, so it is
reported as implausible rather than turned into a growth figure.
"""

from __future__ import annotations

MAX_GROWTH = 0.5
COPY_TOLERANCE = 1e-5  # relative: 18,533.50 vs 18,533.49 is a copy


def classify_mod_value(mod_value: float | None, orig_value: float | None) -> str:
    """change | copy | new_total | implausible | unknown."""
    if mod_value is None or orig_value is None or orig_value <= 1.0 or mod_value <= 1.0:
        return "unknown"
    ratio = mod_value / orig_value
    if abs(ratio - 1.0) <= COPY_TOLERANCE:
        return "copy"
    if ratio <= MAX_GROWTH:
        return "change"
    if 1.0 < ratio <= 1.0 + MAX_GROWTH:
        return "new_total"
    return "implausible"


def contract_growth(mod_value: float, orig_value: float) -> float | None:
    """Growth factor (change / original), or None when not computable."""
    kind = classify_mod_value(mod_value, orig_value)
    if kind == "change":
        return mod_value / orig_value
    if kind == "new_total":
        return (mod_value - orig_value) / orig_value
    return None


def plausible_growth(growth: float | None) -> float | None:
    """Keep a growth figure only within the legal cap (±50%)."""
    if growth is None or abs(growth) > MAX_GROWTH:
        return None
    return growth


def row_growth(field: float | None, text: float | None) -> tuple[str, float] | None:
    """One growth per modification: an amount stated in words beats the
    value field (which is often a stale copy); never both."""
    t = plausible_growth(text)
    if t is not None:
        return "text", t
    f = plausible_growth(field)
    if f is not None:
        return "field", f
    return None
