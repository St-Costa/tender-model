"""Tests for the participation model (synthetic data)."""

import numpy as np

from tender_model.participation import (
    fit_poisson,
    fit_propensity_model,
    predict_lam,
    tender_row,
)


def test_tender_row_includes_quality_and_green():
    base = {"value": 3e7, "criterion": "price", "nuts": "SE110"}
    assert tender_row(base) == [1.0, tender_row(base)[1], 1.0, 1.0, 0.0, 0.0]
    assert tender_row({**base, "has_quality": True, "has_env": True})[-2:] == [1.0, 1.0]


def test_poisson_recovers_positive_value_effect():
    rng = np.random.default_rng(2)
    rows, ns = [], []
    for _ in range(200):
        lv = rng.uniform(np.log(5e6), np.log(3e8))
        lam = np.exp(0.5 + 0.1 * (lv - np.log(3e7)))
        rows.append([1.0, lv, 0.0, 0.0, 0.0, 0.0])
        ns.append(int(rng.poisson(lam)))
    beta = fit_poisson(ns, rows)
    assert beta[1] > 0  # larger tenders draw more bidders
    assert 1.0 < predict_lam(beta, {"value": 3e7, "criterion": "price"}) < 3.0


def test_propensity_backoff():
    recs = [
        {"tenderers": ["a", "b"], "cpv": "45210000", "nuts": "SE110", "criterion": "price"},
        {"tenderers": ["a", "c"], "cpv": "45210000", "nuts": "SE110", "criterion": "price"},
    ]
    prop = fit_propensity_model(recs)
    # 'a' bids always in this cell: high propensity.
    assert prop.p_bid("a", recs[0]) > prop.p_bid("c", recs[0])
    # Unknown firm: small but nonzero.
    assert 0 < prop.p_bid("zzz", recs[0]) < 0.5
