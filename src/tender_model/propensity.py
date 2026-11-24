"""Bidding propensity: how likely a company is to bid on a given tender.

In Swedish award notices every bidder is published, so for each tender we
know which active companies bid and which did not. The production estimate
is a frequency table: the observed bid rate of company-tender pairs with the
same number of earlier bids for the buyer and on the same work in the same
region (`Table`). A logistic regression on the same counts is kept for
comparison. Features, known before the tender:

- earlier bids for the same buyer, log(1 + count);
- earlier bids on the same kind of work (CPV group) in the same region
  (NUTS 2), log(1 + count);
- earlier bids of any kind (how active the company is), log(1 + count).

"Earlier" means strictly before the tender in publication order, so the
features never use the tender's own outcome. Candidates for a tender are the
companies with at least one earlier bid.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize

from .crowding import cpv_group

FEATURES = ["intercept", "log_buyer_bids", "log_work_region_bids", "log_all_bids"]


def order_key(publication_number: str) -> tuple[int, int, str]:
    """Publication order: year, then the running number ("123456-2025#LOT-1")."""
    base, _, lot = publication_number.partition("#")
    number, _, year = base.partition("-")
    return int(year), int(number), lot


def cell_of(tender: dict) -> tuple[str, str]:
    return cpv_group(tender.get("cpv")), (tender.get("nuts") or "")[:4]


@dataclass
class History:
    """Running bid counts per company, updated tender by tender."""

    by_buyer: dict[str, Counter]
    by_cell: dict[str, Counter]
    total: Counter

    @classmethod
    def empty(cls) -> History:
        return cls({}, {}, Counter())

    def features(self, firm: str, buyer: str, cell: tuple[str, str]) -> list[float]:
        return [
            1.0,
            math.log1p(self.by_buyer.get(firm, Counter()).get(buyer, 0)),
            math.log1p(self.by_cell.get(firm, Counter()).get(cell, 0)),
            math.log1p(self.total.get(firm, 0)),
        ]

    def add(self, firm: str, buyer: str, cell: tuple[str, str]) -> None:
        self.by_buyer.setdefault(firm, Counter())[buyer] += 1
        self.by_cell.setdefault(firm, Counter())[cell] += 1
        self.total[firm] += 1


def build_rows(tenders: list[dict]) -> tuple[np.ndarray, np.ndarray, np.ndarray, History]:
    """Feature rows for every (active company, tender) pair, in publication order.

    `tenders` items: {id, buyer (normalised), cpv, nuts, tenderers}. Returns
    X, y (1 if the company bid), the year of each row, and the history after
    the last tender (for scoring new tenders).
    """
    hist = History.empty()
    X, y, years = [], [], []
    for t in sorted(tenders, key=lambda r: order_key(r["id"])):
        cell = cell_of(t)
        buyer = t["buyer"]
        bidders = set(t["tenderers"])
        year = order_key(t["id"])[0]
        # Sorted, so rows come out in the same order on every run.
        for firm in sorted(hist.total):
            X.append(hist.features(firm, buyer, cell))
            y.append(1.0 if firm in bidders else 0.0)
            years.append(year)
        for firm in sorted(bidders):
            hist.add(firm, buyer, cell)
    return np.array(X), np.array(y), np.array(years), hist


@dataclass
class Model:
    beta: np.ndarray

    def prob(self, X: np.ndarray) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-(X @ self.beta)))


def fit(X: np.ndarray, y: np.ndarray, l2: float = 1e-3) -> Model:
    """Maximum likelihood logistic regression with a tiny ridge for stability."""

    def nll(b: np.ndarray):
        z = X @ b
        p = 1.0 / (1.0 + np.exp(-z))
        loss = float(np.sum(np.logaddexp(0.0, z) - y * z) + l2 * (b @ b))
        grad = X.T @ (p - y) + 2 * l2 * b
        return loss, grad

    res = minimize(nll, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B")
    return Model(np.asarray(res.x))


def auc(scores: np.ndarray, labels: np.ndarray) -> float:
    """Area under the ROC curve (rank formula, ties averaged)."""
    from scipy.stats import rankdata

    ranks = rankdata(scores)
    pos = labels == 1
    n_pos, n_neg = pos.sum(), (~pos).sum()
    return float((ranks[pos].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


BUYER_BUCKETS = ((0, 0), (1, 1), (2, 3), (4, None))
CELL_BUCKETS = ((0, 0), (1, 2), (3, 5), (6, None))


def bucket(count: int, buckets) -> int:
    for i, (lo, hi) in enumerate(buckets):
        if count >= lo and (hi is None or count <= hi):
            return i
    raise ValueError(count)


def bucket_label(i: int, buckets) -> str:
    lo, hi = buckets[i]
    return f"{lo}+" if hi is None else (str(lo) if lo == hi else f"{lo}-{hi}")


@dataclass
class Table:
    """Observed bid rate by (earlier bids for the buyer, earlier bids on the work in the region).

    rate[i][j] = bids / chances among company-tender pairs in that cell, with
    a weak prior (half a bid at the overall rate) so empty cells are not 0.
    """

    rate: list[list[float]]
    pairs: list[list[int]]

    def prob(self, buyer_bids: int, cell_bids: int) -> float:
        return self.rate[bucket(buyer_bids, BUYER_BUCKETS)][bucket(cell_bids, CELL_BUCKETS)]


def counts_from_rows(X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Recover the raw counts from the log1p features of build_rows."""
    return np.rint(np.expm1(X[:, 1])).astype(int), np.rint(np.expm1(X[:, 2])).astype(int)


def fit_table(buyer: np.ndarray, cell: np.ndarray, y: np.ndarray) -> Table:
    overall = float(y.mean())
    nb, nc = len(BUYER_BUCKETS), len(CELL_BUCKETS)
    bi = np.array([bucket(int(v), BUYER_BUCKETS) for v in buyer])
    ci = np.array([bucket(int(v), CELL_BUCKETS) for v in cell])
    rate = [[0.0] * nc for _ in range(nb)]
    pairs = [[0] * nc for _ in range(nb)]
    for i in range(nb):
        for j in range(nc):
            m = (bi == i) & (ci == j)
            pairs[i][j] = int(m.sum())
            rate[i][j] = float((y[m].sum() + 0.5 * overall) / (m.sum() + 0.5))
    return Table(rate, pairs)
