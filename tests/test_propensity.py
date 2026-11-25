"""Bidding propensity: counts use only earlier tenders, buckets and table."""

import numpy as np
import pytest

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


def test_row_tenders_matches_build_rows():
    X, _, _, _ = P.build_rows(tenders())
    idx = P.row_tenders(tenders())
    assert len(idx) == len(X)
    assert list(idx) == [1, 1, 2, 2]  # tender 1 has no candidates yet


def _two_top_cells():
    # (2-3, 3-5): 10 pairs, 6 bids; (4+, 6+): 10 pairs, 2 bids; plus some low pairs.
    buyer = np.array([2] * 10 + [4] * 10 + [0] * 80)
    cell = np.array([3] * 10 + [6] * 10 + [0] * 80)
    y = np.array([1.0] * 6 + [0.0] * 4 + [1.0] * 2 + [0.0] * 8 + [0.0] * 80)
    return buyer, cell, y


def test_merged_table_pools_the_top_block():
    buyer, cell, y = _two_top_cells()
    t = P.fit_table_merged(buyer, cell, y)
    assert t.prob(2, 3) == t.prob(4, 6) == t.prob(9, 9)
    assert 0.35 < t.prob(2, 3) < 0.45  # 8 bids in 20 pairs
    assert t.prob(0, 0) == P.fit_table(buyer, cell, y).prob(0, 0)  # other cells untouched


def test_eb_table_shrinks_toward_the_row():
    rng = np.random.default_rng(0)
    # Row "1 earlier bid for the buyer": three cells with different true rates.
    buyer = np.array([1] * 3000)
    cell = np.repeat([1, 3, 6], 1000)
    y = (rng.random(3000) < np.repeat([0.05, 0.10, 0.30], 1000)).astype(float)
    eb, m = P.fit_table_eb(buyer, cell, y)
    raw = P.fit_table(buyer, cell, y)
    row = y.mean()
    assert m > 0
    for c in (1, 3, 6):
        lo, hi = sorted([raw.prob(1, c), row])
        assert lo - 1e-9 <= eb.prob(1, c) <= hi + 1e-9


def test_isotonic_is_monotone_and_corrects_overconfidence():
    p = np.array([0.1] * 100 + [0.3] * 100 + [0.5] * 100)
    y = np.array([0.0] * 90 + [1.0] * 10 + [0.0] * 60 + [1.0] * 40 + [0.0] * 80 + [1.0] * 20)
    iso = P.fit_isotonic(p, y)
    out = iso(np.array([0.1, 0.3, 0.5]))
    assert np.all(np.diff(out) >= 0)
    assert out[0] == pytest.approx(0.1)
    assert out[1] == out[2] == pytest.approx(0.3)  # 0.4 and 0.2 pooled


def test_top_gap_sign():
    p = np.array([0.3, 0.3, 0.01])
    y = np.array([0.0, 0.0, 1.0])
    assert P.top_gap(p, y, p >= 0.2) == pytest.approx(0.3)
