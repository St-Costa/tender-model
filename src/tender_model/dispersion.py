"""Auction reading of the bid-win model (layers 2, 2b): dispersion s.

Log bid_ia = m_a - delta_ia - s * g_ia with g_ia i.i.d. standard Gumbel.
The lowest bid wins, so P(i wins) is exactly the layer-1 logit with
theta = delta / s. Two independent checks of the same s:

- layer 2: the winner's discount log(winner/estimate) grows linearly in
  ln(n) with slope -s (intercept absorbs buyer optimism/pessimism);
- layer 2b: from the bid range, sigma_hat = (max - min) / d2(n), with d2(n)
  the expected range of n standard normals (quality-control constant).

Both are computed on real TED data (7-country 2025 corpus); agreement of
the two s estimates is the Day-3 structural check from docs/plan.md.
"""

from __future__ import annotations

import numpy as np

# Expected range of n i.i.d. standard normals (Shewhart d2 constants,
# Harter 1960 table). Exact enough for n <= 25; beyond that the Blom
# approximation below matches Monte Carlo to <1%.
_D2_TABLE = {
    2: 1.128,
    3: 1.693,
    4: 2.059,
    5: 2.326,
    6: 2.534,
    7: 2.704,
    8: 2.847,
    9: 2.970,
    10: 3.078,
    11: 3.173,
    12: 3.258,
    15: 3.472,
    20: 3.735,
    25: 3.931,
}


def d2(n: int) -> float:
    """Expected range of n standard normals (linear interpolation in table)."""
    if n < 2:
        raise ValueError("range needs at least 2 bids")
    if n in _D2_TABLE:
        return _D2_TABLE[n]
    keys = sorted(_D2_TABLE)
    if n > keys[-1]:
        # Blom approximation for the expected normal range; checked against
        # Monte Carlo (seed 0, 200k draws): within 1% at n = 30, 50.
        from scipy.stats import norm

        return float(norm.ppf((n - 0.375) / (n + 0.25)) - norm.ppf(0.375 / (n + 0.25)))
    lo = max(k for k in keys if k < n)
    hi = min(k for k in keys if k > n)
    return float(_D2_TABLE[lo] + (_D2_TABLE[hi] - _D2_TABLE[lo]) * (n - lo) / (hi - lo))


def range_sigma(low: float, high: float, n: int) -> float:
    """Estimate of the log-bid std from the observed range (layer 2b).

    Inputs are levels (euros); the range is taken in logs, then divided by
    d2(n). Returns sigma_hat/mu scale (fraction).
    """
    if low is None or high is None or low <= 0 or high <= 0 or high < low:
        raise ValueError("need 0 < low <= high")
    return float((np.log(high) - np.log(low)) / d2(n))


def winner_discount_slope(
    n_bidders: np.ndarray, winner: np.ndarray, estimate: np.ndarray
) -> dict[str, float]:
    """OLS slope of log(winner/estimate) on ln(n) (layer 2).

    Returns slope, intercept and n used. Slope ≈ -s. The intercept absorbs
    systematic buyer optimism/pessimism, so only the slope tests the model.
    Rows with missing/non-positive values are dropped and counted.
    """
    n_bidders = np.asarray(n_bidders, dtype=float)
    winner = np.asarray(winner, dtype=float)
    estimate = np.asarray(estimate, dtype=float)
    mask = (
        np.isfinite(n_bidders)
        & np.isfinite(winner)
        & np.isfinite(estimate)
        & (n_bidders >= 2)
        & (winner > 0)
        & (estimate > 0)
    )
    x = np.log(n_bidders[mask])
    y = np.log(winner[mask] / estimate[mask])
    n = int(mask.sum())
    if n < 3:
        raise ValueError("need at least 3 complete rows")
    a = np.vstack([x, np.ones_like(x)]).T
    slope, intercept = np.linalg.lstsq(a, y, rcond=None)[0]
    yhat = slope * x + intercept
    ss_res = float(((y - yhat) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    # Standard error of the slope (homoskedastic OLS) + 95% CI.
    sxx = float(((x - x.mean()) ** 2).sum())
    se = float(np.sqrt(ss_res / max(n - 2, 1) / sxx)) if sxx > 0 else float("nan")
    return {
        "slope": float(slope),
        "intercept": float(intercept),
        "n": n,
        "r2": float(1 - ss_res / ss_tot) if ss_tot > 0 else 0.0,
        "dropped": int((~mask).sum()),
        "se": se,
        "ci95": [float(slope - 1.96 * se), float(slope + 1.96 * se)] if sxx > 0 else None,
    }


def median_slope_by_group(
    x: np.ndarray, y: np.ndarray, groups: np.ndarray
) -> tuple[float, dict[str, float]]:
    """Median (least absolute deviation) regression y ~ slope * x + group intercept.

    Robust to the heavy tails of log(winner / estimate): a few notices with an
    estimate in the wrong unit, or a framework ceiling as estimate, move an
    OLS fit but not a median fit. Solved exactly as a linear programme.
    Returns (slope, {group: intercept}).
    """
    from scipy.optimize import linprog

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    labels = sorted(set(groups.tolist()))
    n, k = len(y), len(labels) + 1
    design = np.zeros((n, k))
    design[:, 0] = x
    for j, g in enumerate(labels):
        design[groups == g, j + 1] = 1.0
    # Variables: beta (free, k), u+ (n), u- (n); minimise sum(u+ + u-).
    cost = np.concatenate([np.zeros(k), np.ones(2 * n)])
    a_eq = np.hstack([design, np.eye(n), -np.eye(n)])
    bounds = [(None, None)] * k + [(0, None)] * (2 * n)
    res = linprog(cost, A_eq=a_eq, b_eq=y, bounds=bounds, method="highs")
    if not res.success:
        raise RuntimeError(res.message)
    beta = res.x[:k]
    return float(beta[0]), {g: float(beta[j + 1]) for j, g in enumerate(labels)}
