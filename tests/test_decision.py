"""Decision layer: long-shot rule under 1/n and its expected loss."""

import pytest

from tender_model.decision import BASE, CONSERVATIVE, OPTIMISTIC, band_of, usual_competitors


def test_thresholds_match_thresholds_doc():
    assert BASE.threshold == pytest.approx(0.20)
    assert OPTIMISTIC.threshold == pytest.approx(0.10)
    assert CONSERVATIVE.threshold == pytest.approx(0.50)


def test_min_bidders():
    assert BASE.min_bidders() == 6  # 1/5 = 20% is not below 20%
    assert OPTIMISTIC.min_bidders() == 11
    assert CONSERVATIVE.min_bidders() == 3


def test_expected_loss():
    # 10 bidders, 10 MSEK: (0.006 - 0.03/10) * 10M = 30k.
    assert BASE.expected_loss(10, 10_000_000.0) == pytest.approx(30_000.0)
    assert BASE.expected_loss(5, 10_000_000.0) == 0.0
    assert BASE.expected_loss(10, None) == 0.0


def test_bands():
    assert [band_of(n) for n in (2, 3, 4, 5, 6, 9, 10, 40)] == [
        "2-3",
        "2-3",
        "4-5",
        "4-5",
        "6-9",
        "6-9",
        "10+",
        "10+",
    ]
    with pytest.raises(ValueError):
        band_of(1)


def test_usual_competitors():
    recs = [
        {"tenderers": ["a", "b", "c"]},
        {"tenderers": ["a", "b"]},
        {"tenderers": ["a", "d"]},
    ]
    assert usual_competitors("a", recs, top=2)[0] == ("b", 2)


def test_bidders_loss_counts_only_long_shots_for_every_bidder():
    from tender_model.decision import BASE, bidders_loss

    # 10 bidders on 100: each loses (0.006 - 0.003) * 100 = 0.3, all ten 3.0.
    # 4 bidders is not a long shot at the base scenario: adds nothing.
    assert bidders_loss([(10, 100.0), (4, 100.0)], BASE) == pytest.approx(3.0)
    assert bidders_loss([(10, 0.0)], BASE) == 0.0


def test_lost_bid_cost_counts_only_losing_bids_on_crowded_tenders():
    from tender_model.decision import lost_bid_cost

    tenders = [(6, 100.0), (8, 50.0), (3, 1000.0), (7, None)]
    # 5 losers x 1% x 100 + 7 losers x 1% x 50; the 3-bidder and no-value tenders add nothing
    assert lost_bid_cost(tenders, 0.01, 6) == pytest.approx(5.0 + 3.5)
