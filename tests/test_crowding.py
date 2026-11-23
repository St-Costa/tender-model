"""Crowding model: negative binomial pieces and the pre-registered design."""

import math

import numpy as np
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
