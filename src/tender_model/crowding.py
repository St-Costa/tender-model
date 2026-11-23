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

    Var(y) = mu + alpha * mu^2.
    """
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
        features=FEATURES[:k],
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
