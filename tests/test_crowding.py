"""Crowding model: negative binomial pieces and the pre-registered design."""

import math

import numpy as np
import pytest
from scipy.stats import nbinom

from tender_model import crowding as C


def test_nb_logpmf_matches_scipy():
    mu, alpha = 4.0, 0.3
    r = 1 / alpha
    y = np.arange(0, 15, dtype=float)
    ours = C.nb_logpmf(y, np.full_like(y, mu), alpha)
    ref = nbinom.logpmf(y, r, r / (r + mu))
    assert np.allclose(ours, ref)


def test_fit_nb_recovers_parameters():
    rng = np.random.default_rng(0)
    n = 4000
    x = rng.normal(size=n)
    X = np.column_stack([np.ones(n), x])
    mu = np.exp(1.2 + 0.4 * x)
    alpha = 0.25
    r = 1 / alpha
    y = rng.negative_binomial(r, r / (r + mu)).astype(float)
    m = C.fit_nb(X, y, 0.0)
    assert abs(m.beta[0] - 1.2) < 0.05
    assert abs(m.beta[1] - 0.4) < 0.05
    assert abs(m.alpha - alpha) < 0.05


def test_design_row_follows_registered_order():
    row = C.design_row(
        {
            "estimate": math.e**17,
            "price_only": True,
            "procedure": "open",
            "framework": False,
            "nuts": "SE110",
            "cpv": "45233140",
        },
        median_log_estimate=16.0,
    )
    assert dict(zip(C.FEATURES, row, strict=True)) == {
        "intercept": 1.0,
        "log_estimate": 17.0,
        "estimate_missing": 0.0,
        "price_only": 1.0,
        "open_procedure": 1.0,
        "framework": 0.0,
        "stockholm": 1.0,
        "cpv_buildings": 0.0,
        "cpv_engineering": 0.0,
        "cpv_roads_rail": 1.0,
        "cpv_installation": 0.0,
    }


def test_missing_estimate_uses_median_and_flag():
    row = C.design_row({"estimate": None, "cpv": "45000000"}, median_log_estimate=16.0)
    assert row[1:3] == [16.0, 1.0]
    assert row[7:] == [0.0, 0.0, 0.0, 0.0]


def test_probabilities_are_consistent():
    m = C.NBModel(
        beta=np.array([math.log(5.0)]), alpha=0.2, median_log_estimate=0.0, features=["intercept"]
    )
    X = np.ones((1, 1))
    assert 0.0 < m.prob_at_least(X, 6)[0] < 1.0
    inv = m.expected_inverse(X)[0]
    assert 1 / 6 < inv < 1.0  # Jensen: E[1/n] > 1/E[n] for n >= 1


def test_paired_bootstrap_brackets_the_mean():
    diff = np.random.default_rng(1).normal(0.05, 0.3, 1000)
    lo, hi = C.paired_bootstrap(diff, resamples=500, seed=0)
    assert lo < diff.mean() < hi


def test_poisson_limit_matches_scipy():
    from scipy.stats import poisson

    y = np.arange(0, 15, dtype=float)
    assert np.allclose(C.nb_logpmf(y, np.full_like(y, 3.5), 0.0), poisson.logpmf(y, 3.5))


def test_fit_poisson_recovers_parameters():
    rng = np.random.default_rng(0)
    x = rng.normal(size=4000)
    X = np.column_stack([np.ones(4000), x])
    y = rng.poisson(np.exp(1.0 + 0.3 * x)).astype(float)
    m = C.fit_poisson(X, y, 0.0)
    assert m.alpha == 0.0
    assert abs(m.beta[0] - 1.0) < 0.05 and abs(m.beta[1] - 0.3) < 0.05


def test_expected_abs_error_poisson_exact():
    # Poisson(1): E|Y - 1| = 2 * P(Y = 0) = 2 / e.
    assert C.expected_abs_error(np.array([1.0]), 0.0)[0] == pytest.approx(2 / math.e)


def test_expected_abs_error_grows_with_dispersion():
    mu = np.array([4.6])
    pois, nb = C.expected_abs_error(mu, 0.0)[0], C.expected_abs_error(mu, 0.22)[0]
    assert pois < nb


def test_buyer_history_leaves_own_notice_out():
    hist = C.BuyerHistory.fit(["a", "a", "b"], np.array([2.0, 10.0, 4.0]))
    # The first "a" notice sees only the other one (10), never its own 2.
    with_own_left_out = hist.feature("a", own=2.0)
    other = C.BuyerHistory.fit(["a"], np.array([10.0]))
    other.mean = hist.mean
    assert with_own_left_out == pytest.approx(other.feature("a"))
    # A buyer with one notice, scored as a training row, looks unseen.
    assert hist.feature("b", own=4.0) == 0.0
    assert hist.feature("unseen") == 0.0


def test_buyer_history_shrinks_toward_mean():
    hist = C.BuyerHistory.fit(["a"] * 2 + ["b"] * 50, np.array([12.0, 12.0] + [4.0] * 50))
    few, raw = hist.feature("a"), math.log(12.0 / hist.mean)
    assert 0.0 < few < raw


def test_extended_row_order():
    hist = C.BuyerHistory.fit(["x"], np.array([4.0]))
    row = C.extended_row({"nuts": "SE232", "cpv": "45233140", "buyer": "x"}, 16.0, hist)
    named = dict(zip(C.EXTENDED, row, strict=True))
    assert named["nuts_SE23"] == 1.0 and named["cpv_45233"] == 1.0
    assert named["cpv_roads_rail"] == 1.0 and named["stockholm"] == 0.0
    assert sum(named[f"nuts_{r}"] for r in C.REGIONS) == 1.0


def test_interval_covers_the_central_mass():
    import numpy as np

    from tender_model.crowding import NBModel, nb_logpmf

    model = NBModel(
        beta=np.array([np.log(5.0)]), alpha=0.2, median_log_estimate=0.0, features=["c"]
    )
    lo, hi = model.interval(np.ones((1, 1)), 0.8)
    ns = np.arange(0, 201, dtype=float)
    p = np.exp(nb_logpmf(ns, np.full_like(ns, 5.0), 0.2))
    assert lo[0] < 5 < hi[0]
    assert p[lo[0] : hi[0] + 1].sum() >= 0.8
