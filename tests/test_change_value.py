"""Tests for modification value classification (synthetic, no network)."""

from tender_model.change_value import (
    classify_mod_value,
    contract_growth,
    plausible_growth,
    row_growth,
)


def test_delta_below_original_is_change():
    assert classify_mod_value(57060.0, 117257.54) == "change"
    assert contract_growth(57060.0, 117257.54) == 57060.0 / 117257.54


def test_exact_match_is_copy_without_growth():
    assert classify_mod_value(401035.34, 401035.34) == "copy"
    assert contract_growth(401035.34, 401035.34) is None


def test_slightly_above_is_new_total():
    assert classify_mod_value(1326245.13, 1303068.70) == "new_total"
    assert abs(contract_growth(1326245.13, 1303068.70) - 0.0178) < 1e-3


def test_far_above_is_implausible():
    # A 4.5x "change" breaks the 50% legal cap: another lot's value or an
    # entry error, never a growth figure (was read as +351% growth).
    assert classify_mod_value(860134.52, 190758.5) == "implausible"
    assert contract_growth(860134.52, 190758.5) is None


def test_rounded_copy_is_copy_not_full_change():
    # Regression: 1,631,312.99 on 1,631,317.00 was read as a +99.9998% change.
    assert classify_mod_value(1631312.99, 1631317.0) == "copy"
    assert contract_growth(1631312.99, 1631317.0) is None


def test_change_above_half_is_implausible():
    assert classify_mod_value(90000.0, 100000.0) == "implausible"
    assert classify_mod_value(50000.0, 100000.0) == "change"


def test_text_growth_wins_and_is_capped():
    assert row_growth(0.2, 0.1) == ("text", 0.1)
    assert row_growth(0.2, None) == ("field", 0.2)
    assert row_growth(0.2, 11.7) == ("field", 0.2)
    assert row_growth(None, -0.99) is None
    assert plausible_growth(-0.3) == -0.3


def test_placeholders_are_unknown():
    assert classify_mod_value(0.01, 100.0) == "unknown"
    assert classify_mod_value(None, 100.0) == "unknown"
    assert classify_mod_value(50.0, None) == "unknown"
