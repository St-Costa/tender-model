"""Crowding model: how many tenders a newly published tender will receive.

Specification frozen in docs/model/preregistration.md (Test 1). Negative
binomial regression (NB2, log link) on predictors known on publication day;
baseline is the same distribution with an intercept only.

Why it matters: the bid-win model shows that, once the competitors are
known, the chance of winning is close to 1/n (docs/model/results.md). The
number of competitors is then the main thing a firm can anticipate before
deciding to bid, and the expected 1/n is the ex-ante win chance.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from scipy.special import gammaln
from scipy.stats import nbinom, poisson

FEATURES = [
    "intercept",
    "log_estimate",
    "estimate_missing",
    "price_only",
    "open_procedure",
    "framework",
    "stockholm",
    "cpv_buildings",
    "cpv_engineering",
    "cpv_roads_rail",
    "cpv_installation",
]


def cpv_group(cpv: str | None) -> str:
    """Work type from the CPV code (reference group: "other")."""
    c = (cpv or "")[:4]
    if c == "4521":
        return "buildings"
    if c == "4522":
        return "engineering"
    if c == "4523":
        return "roads_rail"
    if c in ("4532", "4533"):
        return "installation"
    return "other"


def design_row(notice: dict, median_log_estimate: float) -> list[float]:
    """Predictors for one notice, in FEATURES order.

    `notice` keys: estimate, price_only, procedure, framework, nuts, cpv.
    A missing estimate takes the training median and sets the missing flag.
    """
    est = notice.get("estimate")
    missing = not (est and est > 0)
    group = cpv_group(notice.get("cpv"))
    return [
        1.0,
        median_log_estimate if missing else math.log(est),
        1.0 if missing else 0.0,
        1.0 if notice.get("price_only") else 0.0,
        1.0 if notice.get("procedure") == "open" else 0.0,
        1.0 if notice.get("framework") else 0.0,
        1.0 if (notice.get("nuts") or "") == "SE110" else 0.0,
        1.0 if group == "buildings" else 0.0,
        1.0 if group == "engineering" else 0.0,
        1.0 if group == "roads_rail" else 0.0,
        1.0 if group == "installation" else 0.0,
    ]


def nb_logpmf(y: np.ndarray, mu: np.ndarray, alpha: float) -> np.ndarray:
    """Log probability of counts y under NB2 with mean mu and dispersion alpha.

    Var(y) = mu + alpha * mu^2. alpha = 0 is the Poisson limit.
    """
    if alpha == 0:
        return y * np.log(mu) - mu - gammaln(y + 1.0)
    r = 1.0 / alpha
    return (
        gammaln(y + r)
        - gammaln(r)
        - gammaln(y + 1.0)
        + r * np.log(r / (r + mu))
        + y * np.log(mu / (r + mu))
    )


@dataclass
class NBModel:
    beta: np.ndarray
    alpha: float
    median_log_estimate: float
    features: list[str]

    def mean(self, X: np.ndarray) -> np.ndarray:
        return np.exp(X @ self.beta)

    def logpmf(self, X: np.ndarray, y: np.ndarray) -> np.ndarray:
        return nb_logpmf(y, self.mean(X), self.alpha)

    def prob_at_least(self, X: np.ndarray, k: int) -> np.ndarray:
        """P(n >= k) for each row."""
        mu = self.mean(X)
        below = np.zeros_like(mu)
        for j in range(k):
            below += np.exp(nb_logpmf(np.full_like(mu, j), mu, self.alpha))
        return 1.0 - below

    def interval(
        self, X: np.ndarray, level: float, n_max: int = 200
    ) -> tuple[np.ndarray, np.ndarray]:
        """Central predictive interval [lo, hi] of the count, per row."""
        mu = self.mean(X)
        ns = np.arange(0, n_max + 1, dtype=float)
        tail = (1 - level) / 2
        lo, hi = np.empty(len(mu), dtype=int), np.empty(len(mu), dtype=int)
        for i, m in enumerate(mu):
            cdf = np.cumsum(np.exp(nb_logpmf(ns, np.full_like(ns, m), self.alpha)))
            lo[i] = int(np.searchsorted(cdf, tail))
            hi[i] = int(np.searchsorted(cdf, 1 - tail))
        return lo, hi

    def expected_inverse(self, X: np.ndarray, n_max: int = 200) -> np.ndarray:
        """E[1/n | n >= 1]: the ex-ante win chance when winning is about 1/n."""
        mu = self.mean(X)
        ns = np.arange(1, n_max + 1, dtype=float)
        out = np.empty_like(mu)
        for i, m in enumerate(mu):
            p = np.exp(nb_logpmf(ns, np.full_like(ns, m), self.alpha))
            out[i] = float((p / ns).sum() / p.sum())
        return out


def fit_nb(X: np.ndarray, y: np.ndarray, median_log_estimate: float) -> NBModel:
    """Maximum-likelihood NB2 fit; parameters (beta, log alpha)."""
    k = X.shape[1]

    def nll(params: np.ndarray) -> float:
        beta, log_alpha = params[:k], params[k]
        mu = np.exp(np.clip(X @ beta, -20, 20))
        return -float(nb_logpmf(y, mu, math.exp(log_alpha)).sum())

    start = np.zeros(k + 1)
    start[0] = math.log(max(y.mean(), 1e-6))
    res = minimize(nll, start, method="L-BFGS-B")
    if not res.success:
        res = minimize(nll, res.x, method="Nelder-Mead", options={"maxiter": 20000})
    return NBModel(
        beta=np.asarray(res.x[:k]),
        alpha=float(math.exp(res.x[k])),
        median_log_estimate=median_log_estimate,
        features=(FEATURES if k <= len(FEATURES) else EXTENDED)[:k],
    )


def fit_poisson(X: np.ndarray, y: np.ndarray, median_log_estimate: float) -> NBModel:
    """Maximum-likelihood Poisson regression (an NBModel with alpha = 0)."""

    def nll(beta: np.ndarray):
        eta = np.clip(X @ beta, -20, 20)
        mu = np.exp(eta)
        return float((mu - y * eta).sum()), X.T @ (mu - y)

    start = np.zeros(X.shape[1])
    start[0] = math.log(max(y.mean(), 1e-6))
    res = minimize(nll, start, jac=True, method="L-BFGS-B")
    names = FEATURES if X.shape[1] <= len(FEATURES) else EXTENDED
    return NBModel(np.asarray(res.x), 0.0, median_log_estimate, names[: X.shape[1]])


def expected_abs_error(mu: np.ndarray, alpha: float, n_max: int = 400) -> np.ndarray:
    """E|Y - mu| for Y with mean mu: NB2 with dispersion alpha, Poisson if alpha = 0.

    The mean absolute error of an oracle that knows each tender's true mean
    and predicts it: the floor for any point forecast scored the same way.
    """
    ns = np.arange(n_max + 1, dtype=float)
    out = np.empty(len(mu))
    for i, m in enumerate(mu):
        if alpha == 0:
            p = poisson.pmf(ns, m)
        else:
            r = 1.0 / alpha
            p = nbinom.pmf(ns, r, r / (r + m))
        out[i] = float((p * np.abs(ns - m)).sum())
    return out


# Test 3, candidate C2: predictors added to Test 1 (docs/model/preregistration.md).
REGIONS = ["SE21", "SE22", "SE23", "SE31", "SE32", "SE33"]
CPV5 = ["45000", "45210", "45211", "45233", "45262", "45300", "50000"]
EXTENDED = (
    FEATURES + ["buyer_history"] + [f"nuts_{r}" for r in REGIONS] + [f"cpv_{c}" for c in CPV5]
)
BUYER_PRIOR = 5.0


@dataclass
class BuyerHistory:
    """Shrunk mean number of tenders per buyer, from training notices only.

    feature = log((sum + PRIOR * m) / (k + PRIOR) / m), m the training mean.
    A training notice leaves itself out (`own`), so its own count never
    enters its predictor.
    """

    sums: dict[str, float]
    counts: dict[str, int]
    mean: float

    @classmethod
    def fit(cls, buyers: list[str], y: np.ndarray) -> BuyerHistory:
        sums: dict[str, float] = {}
        counts: dict[str, int] = {}
        for b, n in zip(buyers, y, strict=True):
            if b:
                sums[b] = sums.get(b, 0.0) + float(n)
                counts[b] = counts.get(b, 0) + 1
        return cls(sums, counts, float(np.mean(y)))

    def feature(self, buyer: str, own: float | None = None) -> float:
        s, k = self.sums.get(buyer, 0.0), self.counts.get(buyer, 0)
        if own is not None and k:
            s, k = s - own, k - 1
        m = self.mean
        return math.log((s + BUYER_PRIOR * m) / (k + BUYER_PRIOR) / m)


def extended_row(
    notice: dict, median_log_estimate: float, hist: BuyerHistory, own: float | None = None
) -> list[float]:
    """Test 1 predictors, then buyer history, region and finer work type (EXTENDED order).

    `own` is the notice's own count when it is a training row (left out).
    """
    nuts2 = (notice.get("nuts") or "")[:4]
    cpv5 = (notice.get("cpv") or "")[:5]
    return (
        design_row(notice, median_log_estimate)
        + [hist.feature(notice.get("buyer") or "", own)]
        + [1.0 if nuts2 == r else 0.0 for r in REGIONS]
        + [1.0 if cpv5 == c else 0.0 for c in CPV5]
    )


def paired_bootstrap(diff: np.ndarray, resamples: int = 2000, seed: int = 0) -> list[float]:
    """95% interval of the mean of per-item differences (percentile bootstrap)."""
    rng = np.random.default_rng(seed)
    n = len(diff)
    means = np.array([diff[rng.integers(0, n, n)].mean() for _ in range(resamples)])
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def median_log_estimate(notices: list[dict]) -> float:
    logs = sorted(math.log(n["estimate"]) for n in notices if n.get("estimate"))
    return logs[len(logs) // 2] if logs else 0.0
