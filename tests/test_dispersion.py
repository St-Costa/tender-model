"""Tests for the dispersion estimators (layers 2, 2b)."""

import numpy as np
import pytest

from tender_model.dispersion import d2, range_sigma, winner_discount_slope


def test_d2_matches_table_and_grows():
    assert abs(d2(2) - 1.128) < 1e-9
    assert abs(d2(5) - 2.326) < 1e-9
    assert d2(10) > d2(5) > d2(2)
    with pytest.raises(ValueError):
        d2(1)


def test_range_sigma_recovers_known_spread():
    # Log bids ~ Normal(0, 0.10): expected range at n=5 is 2.326 * 0.10.
    assert abs(range_sigma(1.0, float(np.exp(2.326 * 0.10)), 5) - 0.10) < 1e-9
    with pytest.raises(ValueError):
        range_sigma(0.0, 1.0, 3)


def test_winner_discount_slope_recovers_minus_s():
    # Synthetic Gumbel noise with s = 0.10: winner discount slope must be ≈ -s.
    rng = np.random.default_rng(0)
    s = 0.10
    ns, ratios = [], []
    for n in [2, 3, 4, 6, 8, 12]:
        for _ in range(300):
            g = rng.gumbel(0, 1, size=n)
            ratios.append(float(np.exp(-s * g.max())))
            ns.append(n)
    # ratios = winner/consensus by construction; slope of log(ratio) on ln(n) = -s.
    out = winner_discount_slope(np.array(ns), np.array(ratios), np.ones(len(ratios)))
    assert abs(out["slope"] + s) < 0.02
    assert out["n"] == len(ratios)
