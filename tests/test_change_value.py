"""Tests for modification value classification (synthetic, no network)."""

from tender_model.change_value import classify_mod_value, contract_growth


def test_delta_below_original_is_change():
    assert classify_mod_value(57060.0, 117257.54) == "change"
    assert contract_growth(57060.0, 117257.54) == 57060.0 / 117257.54


def test_exact_match_is_copy_without_growth():
    assert classify_mod_value(401035.34, 401035.34) == "copy"
    assert contract_growth(401035.34, 401035.34) is None


def test_slightly_above_is_new_total():
    assert classify_mod_value(1326245.13, 1303068.70) == "new_total"
    assert abs(contract_growth(1326245.13, 1303068.70) - 0.0178) < 1e-3


def test_far_above_is_change():
    assert classify_mod_value(860134.52, 190758.5) == "change"


def test_placeholders_are_unknown():
    assert classify_mod_value(0.01, 100.0) == "unknown"
    assert classify_mod_value(None, 100.0) == "unknown"
    assert classify_mod_value(50.0, None) == "unknown"
