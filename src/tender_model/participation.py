"""Participation model, layer 4: how many bid, and who bids.

Ex-ante win probability must be computable on publication day, before the
competitor set is known: p_exante(i, a) = E[1/(field strength)] over
plausible competitor sets.

- Count: Poisson regression of n_bidders on tender observables
  (log value, price-only dummy, Stockholm dummy). Small and auditable;
  NB overdispersion is reported, not hidden.
- Who: per-firm propensity = Laplace-smoothed rate in the tender's
  NUTS2 x CPV2 cell, backed off to the firm's global rate.
- Ex-ante: Monte Carlo over sampled fields (vectorised draws).

All propensities are estimated on TRAIN tenders only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize


def tender_row(tender: dict) -> list[float]:
    """Observable features for the count model: [1, log value, price, sthlm]."""
    v = tender.get("value")
    lv = math.log(v) if v and v > 0 else math.log(30_000_000.0)  # median fallback, documented
    price = 1.0 if tender.get("criterion") == "price" else 0.0
    sthlm = 1.0 if (tender.get("nuts") or "").startswith("SE11") else 0.0
    return [1.0, lv, price, sthlm]


def fit_poisson(ns: list[int], rows: list[list[float]]) -> np.ndarray:
    """MAP Poisson regression (weak Normal(0,4) prior) via L-BFGS."""
    X = np.asarray(rows, dtype=float)
    y = np.asarray(ns, dtype=float)

    def nll(b: np.ndarray):
        lam = np.exp(X @ b)
        loss = float((lam - y * (X @ b)).sum() + (b**2).sum() / 8.0)
        grad = X.T @ (lam - y) + b / 4.0
        return loss, grad

    return np.asarray(minimize(nll, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B").x)


def predict_lam(beta: np.ndarray, tender: dict) -> float:
    return float(np.exp(np.dot(tender_row(tender), beta)))


@dataclass
class Propensity:
    cell_rate: dict[tuple[str, str, str], float]
    global_rate: dict[str, float]
    n_train_tenders: int


def _cell(tender: dict) -> tuple[str, str, str]:
    nuts2 = (tender.get("nuts") or "??")[:4]
    cpv2 = (tender.get("cpv") or "??")[:2]
    return (nuts2, cpv2, tender.get("criterion") or "?")


def fit_propensity(train_records: list[dict]) -> Propensity:
    """Smoothed P(firm bids | cell): (cell bids + 0.5) / (cell tenders + 1)."""
    n = len(train_records)
    cell_tenders: dict[tuple, int] = {}
    cell_bids: dict[tuple, dict[str, int]] = {}
    firm_bids: dict[str, int] = {}
    for r in train_records:
        c = _cell(r)
        cell_tenders[c] = cell_tenders.get(c, 0) + 1
        for f in r["tenderers"]:
            firm_bids[f] = firm_bids.get(f, 0) + 1
            cell_bids.setdefault(c, {}).setdefault(f, 0)
            cell_bids[c][f] += 1
    return Propensity(cell_rate={}, global_rate={}, n_train_tenders=n)


@dataclass
class PropensityModel:
    cell_bids: dict
    cell_tenders: dict
    firm_bids: dict
    n: int

    def p_bid(self, firm: str, tender: dict) -> float:
        c = _cell(tender)
        cb = self.cell_bids.get(c, {}).get(firm, 0)
        ct = self.cell_tenders.get(c, 0)
        cell = (cb + 0.5) / (ct + 1.0) if ct else 0.0
        glob = (self.firm_bids.get(firm, 0) + 0.5) / (self.n + 1.0)
        # Back off: mostly cell when the cell is observed, else global.
        w = ct / (ct + 5.0)
        return float(w * cell + (1 - w) * glob)


def fit_propensity_model(train_records: list[dict]) -> PropensityModel:
    cell_tenders: dict = {}
    cell_bids: dict = {}
    firm_bids: dict = {}
    for r in train_records:
        c = _cell(r)
        cell_tenders[c] = cell_tenders.get(c, 0) + 1
        for f in r["tenderers"]:
            firm_bids[f] = firm_bids.get(f, 0) + 1
            cell_bids.setdefault(c, {}).setdefault(f, 0)
            cell_bids[c][f] += 1
    return PropensityModel(cell_bids, cell_tenders, firm_bids, len(train_records))


def ex_ante_win_prob(
    firm: str,
    tender: dict,
    theta_by_firm: dict[str, float],
    beta_feat,
    profiles,
    prop: PropensityModel,
    lam: float,
    firms: list[str],
    rng: np.random.Generator,
    draws: int = 200,
) -> float:
    """Monte Carlo ex-ante win prob: sample fields, average conditional prob."""
    from tender_model.features import featurize

    cand = [f for f in firms if f != firm]
    p_bid = np.array([prop.p_bid(f, tender) for f in cand])
    probs = []
    for _ in range(draws):
        k = int(rng.poisson(lam - 1))
        k = max(0, min(k, len(cand)))
        if k == 0:
            field = []
        else:
            # Sample without replacement proportional to propensity.
            w = p_bid / p_bid.sum() if p_bid.sum() > 0 else None
            field = rng.choice(len(cand), size=k, replace=False, p=w).tolist()
        names = [firm] + [cand[i] for i in field]
        t = dict(tender, tenderers=names)
        z = np.array(
            [
                theta_by_firm.get(f, 0.0) + float(np.dot(featurize(t, f, profiles), beta_feat))
                for f in names
            ]
        )
        e = np.exp(z - z.max())
        probs.append(float((e / e.sum())[0]))
    return float(np.mean(probs))
