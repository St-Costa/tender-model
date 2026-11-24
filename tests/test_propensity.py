"""Bidding propensity: counts use only earlier tenders, buckets and table."""

import numpy as np

from tender_model import propensity as P


def tenders():
    return [
        {
            "id": "1-2025",
            "buyer": "kommun a",
            "cpv": "45210000",
            "nuts": "SE110",
            "tenderers": ["x", "y"],
        },
        {
            "id": "2-2025",
            "buyer": "kommun a",
            "cpv": "45210000",
            "nuts": "SE110",
            "tenderers": ["x"],
        },
        {
            "id": "3-2025",
            "buyer": "kommun b",
            "cpv": "45230000",
            "nuts": "SE221",
            "tenderers": ["y"],
        },
    ]


def test_order_key():
    assert P.order_key("12-2025") < P.order_key("3-2026")
    assert P.order_key("3-2025#LOT-2") > P.order_key("3-2025#LOT-1")


def test_build_rows_uses_only_earlier_tenders():
    X, y, years, hist = P.build_rows(tenders())
    # Tender 1: no earlier bidders, no rows. Tender 2: x and y are candidates.
    # Tender 3: x and y again.
    assert len(y) == 4
    buyer, cell = P.counts_from_rows(X)
    # Tender 2 rows: x and y each had one earlier bid with kommun a, same cell.
    assert list(buyer[:2]) == [1, 1] and list(cell[:2]) == [1, 1]
    assert list(y[:2]) == [1.0, 0.0]
    # Tender 3 (kommun b, other cell): nobody had bid there before.
    assert list(buyer[2:]) == [0, 0] and list(cell[2:]) == [0, 0]
    assert hist.total == {"x": 2, "y": 2}
    assert set(years) == {2025}


def test_buckets():
    assert [P.bucket(v, P.BUYER_BUCKETS) for v in (0, 1, 2, 3, 4, 9)] == [0, 1, 2, 2, 3, 3]
    assert P.bucket_label(2, P.CELL_BUCKETS) == "3-5"
    assert P.bucket_label(3, P.BUYER_BUCKETS) == "4+"


def test_fit_table_rates():
    buyer = np.array([0, 0, 0, 0, 4, 4, 4, 4])
    cell = np.array([0, 0, 0, 0, 6, 6, 6, 6])
    y = np.array([0, 0, 0, 0, 1, 1, 0, 1], dtype=float)
    t = P.fit_table(buyer, cell, y)
    assert t.pairs[0][0] == 4 and t.pairs[3][3] == 4
    assert t.prob(0, 0) < 0.1 < 0.6 < t.prob(5, 7) < 0.8


def test_auc():
    assert P.auc(np.array([0.1, 0.2, 0.8, 0.9]), np.array([0, 0, 1, 1])) == 1.0
    assert P.auc(np.array([0.9, 0.8, 0.2, 0.1]), np.array([0, 0, 1, 1])) == 0.0
