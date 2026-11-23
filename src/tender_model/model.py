"""Bid-win model, layers 1 + 3: conditional logit with hierarchical prior.

P(i wins a) = exp(theta_ia) / sum_{j in S(a)} exp(theta_ja),
theta_ia = theta_i + beta . x_ia (firm strength + tender features).

Features x_ia come from tender_model.features (firm x tender, ex-ante).
Layer 3 is the hierarchical prior theta_i ~ Normal(mu, tau) fitted with
NumPyro/NUTS; every strength comes with a credible interval.

Justifiability: fit on 2024-2025, scored out of sample on 2026 against
two naive baselines ("1 in n" and historical win rate) on log-loss and
Brier score. If the model does not beat both, that is reported.
"""

from __future__ import annotations

from dataclasses import dataclass

import jax.numpy as jnp
import numpy as np
from jax import random
from numpyro import sample as npy_sample
from numpyro.distributions import HalfNormal, Normal
from numpyro.infer import MCMC, NUTS
from scipy.optimize import minimize


@dataclass
class ChoiceData:
    firms: list[str]
    index: dict[str, int]
    tenders: list[dict]  # {bidders: [idx], winner: idx}


def build_choice_data(records: list[dict]) -> ChoiceData:
    """Build index + integer choice sets from parsed tenders."""
    firms = sorted({f for r in records for f in r["tenderers"]})
    index = {f: i for i, f in enumerate(firms)}
    tenders = [
        {"bidders": [index[f] for f in r["tenderers"]], "winner": index[r["winner"]]}
        for r in records
    ]
    return ChoiceData(firms=firms, index=index, tenders=tenders)


def loglik_and_probs(theta: np.ndarray, data: ChoiceData) -> tuple[float, list[np.ndarray]]:
    """Total log-likelihood and per-tender win probabilities."""
    ll = 0.0
    probs = []
    for t in data.tenders:
        z = theta[t["bidders"]]
        z = z - z.max()
        e = np.exp(z)
        p = e / e.sum()
        probs.append(p)
        ll += float(np.log(p[t["bidders"].index(t["winner"])] + 1e-300))
    return ll, probs


def fit_map(data: ChoiceData, tau2: float = 0.5) -> np.ndarray:
    """MAP estimate with Normal(0, tau2) prior (L-BFGS, analytic gradient)."""

    def nll(g: np.ndarray):
        loss = float((g**2).sum() / (2 * tau2))
        grad = g / tau2
        for t in data.tenders:
            idx = np.asarray(t["bidders"])
            z = g[idx]
            m = z.max()
            e = np.exp(z - m)
            p = e / e.sum()
            loss -= float(z[t["bidders"].index(t["winner"])] - m - np.log(e.sum()))
            gidx = np.zeros_like(g)
            # d(-log p_winner)/d theta: p - 1[winner]
            contrib = p.copy()
            contrib[t["bidders"].index(t["winner"])] -= 1.0
            np.add.at(gidx, idx, contrib)
            grad = grad + gidx
        return loss, grad

    res = minimize(nll, np.zeros(len(data.firms)), jac=True, method="L-BFGS-B")
    return np.asarray(res.x)


def _numpyro_model(
    n_firms: int,
    n_tenders: int,
    bidder_idx: jnp.ndarray,
    segment: jnp.ndarray,
    winner_pos: jnp.ndarray,
):
    import jax
    import numpyro

    # Non-centred (funnel-safe with sparse firms) + sum-to-zero (identified:
    # only strength differences matter, so the mean is dropped).
    #
    # No tender-level random effect: a term shared by every bidder of a tender
    # cancels in the softmax and is not identified.
    tau = npy_sample("tau", HalfNormal(0.7))
    z = npy_sample("z", Normal(0.0, 1.0).expand([n_firms]))
    theta = tau * z
    theta = theta - theta.mean()
    logits = theta[bidder_idx]
    top = jax.ops.segment_max(logits, segment, num_segments=n_tenders)
    lse = top + jnp.log(
        jax.ops.segment_sum(jnp.exp(logits - top[segment]), segment, num_segments=n_tenders)
    )
    numpyro.factor("loglik", (logits[winner_pos] - lse).sum())


def fit_hierarchical(
    data: ChoiceData,
    num_warmup: int = 500,
    num_samples: int = 500,
    seed: int = 0,
    num_chains: int = 1,
) -> dict[str, np.ndarray]:
    """Full hierarchical fit (layer 3): posterior samples of theta and tau.

    The likelihood is vectorised: one segment per tender, the winner's
    position in the flat bidder array picks its logit.
    """
    flat: list[int] = []
    seg: list[int] = []
    win: list[int] = []
    for a, t in enumerate(data.tenders):
        win.append(len(flat) + t["bidders"].index(t["winner"]))
        flat.extend(t["bidders"])
        seg.extend([a] * len(t["bidders"]))
    mcmc = MCMC(
        NUTS(_numpyro_model),
        num_warmup=num_warmup,
        num_samples=num_samples,
        num_chains=num_chains,
        chain_method="sequential",
        progress_bar=False,
    )
    mcmc.run(
        random.PRNGKey(seed),
        len(data.firms),
        len(data.tenders),
        jnp.asarray(flat, dtype=jnp.int32),
        jnp.asarray(seg, dtype=jnp.int32),
        jnp.asarray(win, dtype=jnp.int32),
    )
    grouped = {k: np.asarray(v) for k, v in mcmc.get_samples(group_by_chain=True).items()}
    post = {k: v.reshape((-1,) + v.shape[2:]) for k, v in grouped.items()}
    theta = post["tau"][:, None] * post["z"]
    post["theta"] = theta - theta.mean(axis=1, keepdims=True)
    post["_by_chain"] = grouped
    return post


def expected_wins(theta: np.ndarray, data: ChoiceData) -> np.ndarray:
    """Sum of win probabilities per firm (in-sample expectation)."""
    exp = np.zeros(len(data.firms))
    for t in data.tenders:
        z = theta[t["bidders"]]
        e = np.exp(z - z.max())
        p = e / e.sum()
        for i, prob in zip(t["bidders"], p, strict=False):
            exp[i] += float(prob)
    return exp


def score(probs_per_tender: list[np.ndarray], data: ChoiceData) -> dict[str, float]:
    """Log-loss and Brier score averaged over tenders."""
    ll, brier = 0.0, 0.0
    for p, t in zip(probs_per_tender, data.tenders, strict=False):
        w = t["bidders"].index(t["winner"])
        ll -= float(np.log(p[w] + 1e-300))
        onehot = np.zeros_like(p)
        onehot[w] = 1.0
        brier += float(((p - onehot) ** 2).sum())
    n = len(data.tenders)
    return {"logloss": ll / n, "brier": brier / n}


def baseline_probs(data: ChoiceData, method: str = "uniform") -> list[np.ndarray]:
    """Naive baselines: 'uniform' (1/n) or 'history' (train win rate)."""
    if method == "uniform":
        return [np.full(len(t["bidders"]), 1.0 / len(t["bidders"])) for t in data.tenders]
    if method == "history":
        wins = np.zeros(len(data.firms))
        bids = np.zeros(len(data.firms))
        for t in data.tenders:
            for b in t["bidders"]:
                bids[b] += 1
            wins[t["winner"]] += 1
        rate = wins / np.maximum(bids, 1)
        out = []
        for t in data.tenders:
            r = np.array([rate[b] for b in t["bidders"]])
            out.append(r / r.sum() if r.sum() > 0 else np.full(len(r), 1.0 / len(r)))
        return out
    raise ValueError(f"unknown baseline {method}")


def fit_map_with_features(
    data: ChoiceData,
    feat_arrays: list[np.ndarray],
    tau2: float = 0.5,
    beta_var: float = 4.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Joint MAP for (theta, beta) with Normal priors.

    feat_arrays[a] is (n_bidders_a x n_features), aligned with data.tenders.
    Returns (theta[n_firms], beta[n_features]).
    """
    n_features = feat_arrays[0].shape[1] if feat_arrays else 0

    def nll(w: np.ndarray):
        theta, beta = w[: len(data.firms)], w[len(data.firms) :]
        loss = float((theta**2).sum() / (2 * tau2) + (beta**2).sum() / (2 * beta_var))
        grad_theta = theta / tau2
        grad_beta = beta / beta_var
        for t, X in zip(data.tenders, feat_arrays, strict=False):
            z = theta[t["bidders"]] + X @ beta
            m = z.max()
            e = np.exp(z - m)
            p = e / e.sum()
            wpos = t["bidders"].index(t["winner"])
            loss -= float(z[wpos] - m - np.log(e.sum()))
            contrib = p.copy()
            contrib[wpos] -= 1.0
            np.add.at(grad_theta, t["bidders"], contrib)
            grad_beta = grad_beta + X.T @ contrib
        return loss, np.concatenate([grad_theta, grad_beta])

    w0 = np.zeros(len(data.firms) + n_features)
    res = minimize(nll, w0, jac=True, method="L-BFGS-B")
    w = np.asarray(res.x)
    return w[: len(data.firms)], w[len(data.firms) :]


def predict_with_features(
    theta: np.ndarray,
    beta: np.ndarray,
    data: ChoiceData,
    feat_arrays: list[np.ndarray],
    theta_by_firm: dict[str, float] | None = None,
    default_theta: float = 0.0,
    temp: float = 1.0,
) -> list[np.ndarray]:
    """Win probabilities with features; unseen firms fall back to default_theta.

    temp rescales logits (temperature scaling, fitted on train): temp > 1
    softens overconfident spreads, temp < 1 sharpens them.
    """
    if theta_by_firm is not None:
        theta = np.array([theta_by_firm.get(f, default_theta) for f in data.firms])
    probs = []
    for t, X in zip(data.tenders, feat_arrays, strict=False):
        z = (theta[t["bidders"]] + X @ beta) / temp
        e = np.exp(z - z.max())
        probs.append(e / e.sum())
    return probs


def fit_temperature(
    data: ChoiceData,
    feat_arrays: list[np.ndarray],
    theta_by_firm: dict[str, float],
    beta: np.ndarray,
    default_theta: float = 0.0,
) -> float:
    """Single-scalar calibration: T minimizing NLL on held-out data (lives there only)."""
    from scipy.optimize import minimize_scalar

    theta = np.array([theta_by_firm.get(f, default_theta) for f in data.firms])

    def nll(logt: float) -> float:
        t = float(np.exp(logt))
        ll = 0.0
        for tn, X in zip(data.tenders, feat_arrays, strict=False):
            z = (theta[tn["bidders"]] + X @ beta) / t
            z = z - z.max()
            e = np.exp(z)
            ll += float(z[tn["bidders"].index(tn["winner"])] - np.log(e.sum()))
        return -ll

    return float(np.exp(minimize_scalar(nll, bounds=(-2.0, 2.0), method="bounded").x))


def fit_features_only(
    data: ChoiceData, feat_arrays: list[np.ndarray], beta_var: float = 4.0
) -> np.ndarray:
    """MAP for beta with no firm strength: P(i wins) = softmax(beta . x_ia).

    With all features zero this is exactly "1 in n", so any gain over the
    uniform baseline comes from the features alone.
    """
    n_features = feat_arrays[0].shape[1] if feat_arrays else 0

    def nll(beta: np.ndarray):
        loss = float((beta**2).sum() / (2 * beta_var))
        grad = beta / beta_var
        for t, X in zip(data.tenders, feat_arrays, strict=True):
            z = X @ beta
            m = z.max()
            e = np.exp(z - m)
            p = e / e.sum()
            w = t["bidders"].index(t["winner"])
            loss -= float(z[w] - m - np.log(e.sum()))
            contrib = p.copy()
            contrib[w] -= 1.0
            grad = grad + X.T @ contrib
        return loss, grad

    res = minimize(nll, np.zeros(n_features), jac=True, method="L-BFGS-B")
    return np.asarray(res.x)
