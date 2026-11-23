"""Out-of-sample validation for the bid-win model (Day-2 gate).

Train 2024-2025, test 2026 (2023 is pre-eForms: 0 usable tenders).
Compares three predictors on log-loss and Brier score:
strength-only MAP, strength + tender features MAP, and two naive
baselines ("1 in n", Laplace-smoothed historical win rate).
Also writes a reliability (calibration) table for the feature model.

Pass criterion from docs/plan.md: the model must beat both baselines
out of sample. If it does not, that is reported and the European
dispersion work stays the main part.

Usage:
    uv run python scripts/validate_model.py
Reads data/ted.duckdb (built by scripts/build_dataset.py --all).
Writes docs/model/validation.json (git-tracked numbers for the report).
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np

from tender_model import award_xml as AX
from tender_model import crowding as C
from tender_model import features as F
from tender_model import model as M
from tender_model import tenders as T

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
OUT = ROOT / "docs" / "model" / "validation.json"
FLAGS = AX.load_flags(ROOT / "data" / "raw")


def load_records(con: duckdb.DuckDBPyConnection, years: list[str]) -> list[dict]:
    """Load tenders with metadata; publication suffix -YEAR is the time split."""
    rows = con.execute(
        "SELECT publication_number, winner, cpv, nuts, buyer, value FROM tenders"
    ).fetchall()
    wanted = {str(y) for y in years}
    records = []
    for pub, winner, cpv, nuts, buyer, value in rows:
        if T.notice_year(pub) not in wanted:
            continue
        bids = con.execute("SELECT firm FROM bids WHERE tender_id = ?", [pub]).fetchall()
        tenderers = [b[0] for b in bids]
        if winner not in tenderers or len(tenderers) < 2:
            continue
        crit = (
            con.execute(
                "SELECT criterion FROM tenders WHERE publication_number = ?", [pub]
            ).fetchone()
            or [None]
        )[0]
        records.append(
            {
                "tenderers": tenderers,
                "winner": winner,
                "cpv": cpv,
                "nuts": nuts,
                "buyer": buyer,
                "value": value,
                "criterion": AX.lot_criterion(FLAGS, pub, crit),
            }
        )
    return records


def feat_arrays(records: list[dict], data: M.ChoiceData, profiles: dict) -> list[np.ndarray]:
    out = []
    for r in records:
        X = np.array([F.featurize(r, f, profiles) for f in r["tenderers"]])
        out.append(X)
    return out


def reliability(probs: list, data: M.ChoiceData, bins: int = 5) -> list[dict]:
    all_p, all_y = [], []
    for p, t in zip(probs, data.tenders, strict=False):
        w = t["bidders"].index(t["winner"])
        for i, pi in enumerate(p):
            all_p.append(float(pi))
            all_y.append(1.0 if i == w else 0.0)
    all_p = np.array(all_p)
    all_y = np.array(all_y)
    edges = np.linspace(0, all_p.max() + 1e-9, bins + 1)
    out = []
    for b in range(bins):
        m = (all_p >= edges[b]) & (all_p < edges[b + 1])
        if m.sum() == 0:
            continue
        out.append(
            {
                "bin": [float(edges[b]), float(edges[b + 1])],
                "mean_pred": float(all_p[m].mean()),
                "empirical": float(all_y[m].mean()),
                "n_bids": int(m.sum()),
            }
        )
    return out


def per_tender_logloss(probs: list, data: M.ChoiceData) -> np.ndarray:
    return np.array(
        [
            -np.log(max(float(p[t["bidders"].index(t["winner"])]), 1e-12))
            for p, t in zip(probs, data.tenders, strict=True)
        ]
    )


def surplus_z(records: list[dict]) -> dict[str, float]:
    """Per firm: (wins - expected under 1/n) / sd under 1/n, firms with >= 5 bids."""
    acc: dict[str, list[float]] = {}
    for r in records:
        p = 1.0 / len(r["tenderers"])
        for f in r["tenderers"]:
            a = acc.setdefault(f, [0.0, 0.0, 0.0, 0])
            a[0] += float(f == r["winner"])
            a[1] += p
            a[2] += p * (1 - p)
            a[3] += 1
    return {f: (w - e) / np.sqrt(v) for f, (w, e, v, n) in acc.items() if n >= 5 and v > 0}


def persistence(a: list[dict], b: list[dict], seed: int = 0) -> dict:
    """Correlation of firms' win surplus vs 1/n between two periods (bootstrap CI)."""
    za, zb = surplus_z(a), surplus_z(b)
    firms = sorted(set(za) & set(zb))
    x = np.array([za[f] for f in firms])
    y = np.array([zb[f] for f in firms])
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(2000):
        i = rng.integers(0, len(firms), len(firms))
        if x[i].std() > 0 and y[i].std() > 0:
            boots.append(float(np.corrcoef(x[i], y[i])[0, 1]))
    return {
        "firms": len(firms),
        "correlation": float(np.corrcoef(x, y)[0, 1]),
        "ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))],
        "variance_ratio_first": float(np.var(x)),
        "variance_ratio_second": float(np.var(y)),
    }


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    # 2023 is pre-eForms (0 usable tenders). Honest time split:
    # fit on 2024, calibrate temperature on 2025 (held-out), test on 2026.
    fit_rec = load_records(con, ["2024"])
    cal_rec = load_records(con, ["2025"])
    test_rec = load_records(con, ["2026"])
    con.close()
    fit = M.build_choice_data(fit_rec)
    cal = M.build_choice_data(cal_rec)
    test = M.build_choice_data(test_rec)
    profiles = F.build_profiles(fit_rec)
    X_fit = feat_arrays(fit_rec, fit, profiles)
    X_cal = feat_arrays(cal_rec, cal, profiles)
    X_test = feat_arrays(test_rec, test, profiles)

    # Strength-only MAP (original gate).
    theta = M.fit_map(fit)
    theta_by_firm = {f: theta[fit.index[f]] for f in fit.firms}
    theta_test = np.array([theta_by_firm.get(f, 0.0) for f in test.firms])
    _, probs_plain = M.loglik_and_probs(theta_test, test)

    # Primary v2 spec (all 5 featurize outputs, no slicing).
    theta_v2, beta_v2 = M.fit_map_with_features(fit, X_fit)
    v2_by_firm = {f: theta_v2[fit.index[f]] for f in fit.firms}
    probs_v2 = M.predict_with_features(theta_v2, beta_v2, test, X_test, theta_by_firm=v2_by_firm)
    # Temperature scaling, fitted on HELD-OUT 2025 (not on train).
    temp = M.fit_temperature(cal, X_cal, v2_by_firm, beta_v2)
    t_by_firm_cal = {f: theta_v2[fit.index[f]] for f in fit.firms}
    probs_cal = M.predict_with_features(
        theta_v2, beta_v2, test, X_test, theta_by_firm=t_by_firm_cal, temp=temp
    )

    uni = M.baseline_probs(test, "uniform")
    wins = np.zeros(len(fit.firms))
    bids = np.zeros(len(fit.firms))
    for t in fit.tenders:
        for b in t["bidders"]:
            bids[b] += 1
        wins[t["winner"]] += 1
    # Laplace smoothing so the baseline never predicts p = 0.
    rate = (wins + 0.5) / (bids + 1.0)
    hist = []
    for t in test.tenders:
        firms = [test.firms[b] for b in t["bidders"]]
        r = np.array([rate[fit.index[f]] if f in fit.index else 0.5 for f in firms])
        r = np.maximum(r, 1e-6)
        hist.append(r / r.sum())

    s_plain = M.score(probs_plain, test)
    s_v2 = M.score(probs_v2, test)
    s_cal = M.score(probs_cal, test)
    s_uni, s_hist = M.score(uni, test), M.score(hist, test)
    # Prior sensitivity: refit the primary spec at several tau2 (fit only).
    tau_grid = {}
    for tau2 in [0.25, 0.5, 1.0, 2.0]:
        th_t, be_t = M.fit_map_with_features(fit, X_fit, tau2=tau2)
        tb_t = {f: th_t[fit.index[f]] for f in fit.firms}
        pr_t = M.predict_with_features(th_t, be_t, test, X_test, theta_by_firm=tb_t)
        sc = M.score(pr_t, test)
        tau_grid[str(tau2)] = {"logloss": sc["logloss"], "brier": sc["brier"]}
    ll_uni = per_tender_logloss(uni, test)
    vs_uniform = {}
    for name, probs in (("primary", probs_v2), ("primary_temperature", probs_cal)):
        d = per_tender_logloss(probs, test) - ll_uni
        vs_uniform[name] = {
            "logloss_difference": float(d.mean()),
            "ci95": C.paired_bootstrap(d, resamples=2000, seed=0),
        }
    result = {
        "note": (
            "Fit 2024, temperature on 2025, test 2026. The 2026 test set was used "
            "several times during development (see docs/model/preregistration.md); "
            "read these numbers as a robust null, not as a clean single test."
        ),
        "tenders": {
            "fit": len(fit.tenders),
            "calibration": len(cal.tenders),
            "test": len(test.tenders),
        },
        "firms": {"fit": len(fit.firms), "test": len(test.firms)},
        "logloss": {
            "uniform_1_in_n": s_uni["logloss"],
            "historical_win_rate": s_hist["logloss"],
            "strength_only": s_plain["logloss"],
            "primary": s_v2["logloss"],
            "primary_temperature": s_cal["logloss"],
        },
        "brier": {
            "uniform_1_in_n": s_uni["brier"],
            "historical_win_rate": s_hist["brier"],
            "strength_only": s_plain["brier"],
            "primary": s_v2["brier"],
            "primary_temperature": s_cal["brier"],
        },
        "vs_uniform": vs_uniform,
        "beta": {n: float(v) for n, v in zip(F.FEATURE_NAMES, beta_v2, strict=False)},
        "temperature": temp,
        "tau2_sensitivity": tau_grid,
        "reliability": reliability(probs_cal, test),
        "persistence_2025_2026": persistence(cal_rec, test_rec),
        "passes_gate": bool(
            s_cal["logloss"] < s_uni["logloss"] and s_cal["logloss"] < s_hist["logloss"]
        ),
    }
    OUT.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
