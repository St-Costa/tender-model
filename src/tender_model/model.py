"""Bid-win model, layers 1 + 3: conditional logit with hierarchical prior.

P(i wins a) = exp(theta_ia) / sum_{j in S(a)} exp(theta_ja),
theta_ia = theta_i + beta . x_ia (firm strength + tender features).

Layer 1 here ships firm strengths only (no x features yet); features land
with the Day-4 participation work. Layer 3 is the hierarchical prior
theta_i ~ Normal(mu, tau) fitted with NumPyro/NUTS; every strength comes
with a credible interval instead of a point guess.

Justifiability: fit on 2023-2024, scored out of sample on 2025-2026
against two naive baselines ("1 in n" and historical win rate) on log-loss
and Brier score. If the model does not beat both, that is reported.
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


def _numpyro_model(n_firms: int, ptr: list[int], bidder_idx: jnp.ndarray, winners: list[int]):
    import numpyro
    from jax.scipy.special import logsumexp

    mu = npy_sample("mu", Normal(0.0, 1.0))
    tau = npy_sample("tau", HalfNormal(1.0))
    theta = npy_sample("theta", Normal(mu, tau).expand([n_firms]))
    # One factor per tender: categorical log-prob of the observed winner.
    # ptr / winners are plain Python ints (static data); only theta is traced.
    for a in range(len(ptr) - 1):
        s, e = ptr[a], ptr[a + 1]
        logits = theta[bidder_idx[s:e]]
        numpyro.factor(f"ll_{a}", logits[winners[a]] - logsumexp(logits))


def fit_hierarchical(
    data: ChoiceData, num_warmup: int = 500, num_samples: int = 500, seed: int = 0
) -> dict[str, np.ndarray]:
    """Full hierarchical fit (layer 3). Returns posterior samples of theta/mu/tau."""
    ptr = [0]
    flat: list[int] = []
    for t in data.tenders:
        flat.extend(t["bidders"])
        ptr.append(len(flat))
    bidder_idx = jnp.asarray(flat, dtype=jnp.int32)
    winners = [t["bidders"].index(t["winner"]) for t in data.tenders]
    mcmc = MCMC(
        NUTS(_numpyro_model), num_warmup=num_warmup, num_samples=num_samples, progress_bar=False
    )
    mcmc.run(random.PRNGKey(seed), len(data.firms), ptr, bidder_idx, winners)
    return {k: np.asarray(v) for k, v in mcmc.get_samples().items()}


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
