"""Pre-registered Test 2: score the frozen bid-win models on new awards.

Spec: docs/model/preregistration.md (Test 2). The models are fitted on data
published up to the freeze date; the test set is every usable Swedish award
notice published after it. Run it again whenever new awards are out: it
downloads what has been published since the freeze, scores it, and writes
docs/model/forward_test.json.

- A, minimal: no firm strength, one feature (log(1 + previous bids of the
  firm with the same buyer)); fitted on all usable tenders up to the freeze.
- B, primary: firm strength (Normal prior, tau2 = 0.5) + four firm x tender
  features; fitted on 2024-2025, temperature fitted on 2026 (held out).

Only single-lot notices are scored (multi-lot recovery needs the XML).
Firms are matched to the training data by organisation number, then by
normalised name; unseen firms get strength 0 (the prior mean).

Usage:
    uv run python scripts/forward_test.py
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import duckdb
import numpy as np

from tender_model import crowding as C
from tender_model import features as F
from tender_model import model as M
from tender_model import ted_api as api
from tender_model import tenders as T

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ted.duckdb"
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "model" / "forward_test.json"
FREEZE = dt.date(2026, 11, 23)
FIRST_READING, DECISION = 150, 300
BUYER_HIST = F.FEATURE_NAMES.index("buyer_hist")


def training_records(con) -> list[dict]:
    rows = con.execute(
        "SELECT publication_number, winner, cpv, nuts, buyer, value, criterion FROM tenders"
    ).fetchall()
    bids: dict[str, list[str]] = {}
    for tid, firm in con.execute("SELECT tender_id, firm FROM bids").fetchall():
        bids.setdefault(tid, []).append(firm)
    keys = ["id", "winner", "cpv", "nuts", "buyer", "value", "criterion"]
    out = []
    for row in rows:
        r = dict(zip(keys, row, strict=True))
        r["tenderers"] = sorted(bids[r["id"]])
        r["year"] = T.notice_year(r["id"])
        out.append(r)
    return out


def identity_maps(con) -> tuple[dict[str, str], dict[str, str]]:
    rows = con.execute("SELECT firm, org_id FROM firms WHERE org_id IS NOT NULL").fetchall()
    by_org = {o: f for f, o in rows}
    by_name = dict(con.execute("SELECT DISTINCT name_norm, firm FROM bids").fetchall())
    return by_org, by_name


def new_awards(today: dt.date) -> list[dict]:
    start = FREEZE + dt.timedelta(days=1)
    if today < start:
        return []
    path = RAW / f"SWE-awards-forward-{today:%Y%m%d}.json"
    if not path.exists():
        q = api.build_award_query("SWE", f"{start:%Y%m%d}", f"{today:%Y%m%d}")
        api.fetch_notices(q, path, max_results=26000)
    return api.load_raw(path)


def resolve(notice: dict, by_org: dict[str, str], by_name: dict[str, str]) -> dict | None:
    if T.usable_reason(notice) is not None:
        return None
    t = T.parse_usable(notice)
    orgs, _ = T.tenderer_records(notice)

    def key(name: str) -> str:
        org = T.canonical_org_id(orgs.get(name))
        return by_org.get(org) or by_name.get(name) or name

    tenderers = sorted({key(n) for n in t["tenderers"]})
    if len(tenderers) < 2:
        return None
    return {
        "id": t["publication_number"],
        "tenderers": tenderers,
        "winner": key(t["winner"]),
        "cpv": t["cpv"],
        "nuts": t["nuts"],
        "buyer": t["buyer"],
        "value": t["value"],
        "criterion": t["criterion"],
    }


def feats(records: list[dict], profiles) -> list[np.ndarray]:
    return [np.array([F.featurize(r, f, profiles) for f in r["tenderers"]]) for r in records]


def logloss(probs: list[np.ndarray], records: list[dict]) -> np.ndarray:
    return np.array(
        [
            -np.log(max(float(p[r["tenderers"].index(r["winner"])]), 1e-12))
            for p, r in zip(probs, records, strict=True)
        ]
    )


def main() -> None:
    today = dt.date.today()
    con = duckdb.connect(str(DB), read_only=True)
    train = training_records(con)
    by_org, by_name = identity_maps(con)
    con.close()

    # A: buyer history only, fitted on everything up to the freeze.
    data_all = M.build_choice_data(train)
    prof_all = F.build_profiles(train)
    X_all = [x[:, [BUYER_HIST]] for x in feats(train, prof_all)]
    beta_a = M.fit_features_only(data_all, X_all)

    # B: primary, fit 2024-2025, temperature on 2026.
    fit_rec = [r for r in train if r["year"] in ("2024", "2025")]
    cal_rec = [r for r in train if r["year"] == "2026"]
    data_fit, data_cal = M.build_choice_data(fit_rec), M.build_choice_data(cal_rec)
    prof_fit = F.build_profiles(fit_rec)
    theta_b, beta_b = M.fit_map_with_features(data_fit, feats(fit_rec, prof_fit))
    theta_by_firm = {f: float(theta_b[data_fit.index[f]]) for f in data_fit.firms}
    temp_b = M.fit_temperature(data_cal, feats(cal_rec, prof_fit), theta_by_firm, beta_b)

    notices = new_awards(today)
    test = [r for r in (resolve(n, by_org, by_name) for n in notices) if r]
    result = {
        "spec": "docs/model/preregistration.md (Test 2)",
        "freeze_date": FREEZE.isoformat(),
        "scored_on": today.isoformat(),
        "new_award_notices": len(notices),
        "test_tenders": len(test),
        "first_reading_at": FIRST_READING,
        "decision_at": DECISION,
        "frozen": {
            "A_beta_buyer_hist": float(beta_a[0]),
            "B_beta": dict(zip(F.FEATURE_NAMES, map(float, beta_b), strict=True)),
            "B_temperature": temp_b,
        },
    }
    if len(test) < FIRST_READING:
        result["status"] = f"waiting: {len(test)} of {FIRST_READING} tenders for a first reading"
    else:
        data_test = M.build_choice_data(test)
        uni = logloss(M.baseline_probs(data_test, "uniform"), test)
        probs_a = M.predict_with_features(
            np.zeros(len(data_test.firms)),
            beta_a,
            data_test,
            [x[:, [BUYER_HIST]] for x in feats(test, prof_all)],
        )
        probs_b = M.predict_with_features(
            theta_b,
            beta_b,
            data_test,
            feats(test, prof_fit),
            theta_by_firm=theta_by_firm,
            temp=temp_b,
        )
        scores = {}
        for name, probs in (("A", probs_a), ("B", probs_b)):
            d = logloss(probs, test) - uni
            ci = C.paired_bootstrap(d, resamples=2000, seed=0)
            scores[name] = {
                "logloss": float(logloss(probs, test).mean()),
                "difference_vs_uniform": float(d.mean()),
                "ci95": ci,
                "passes": bool(d.mean() < 0 and ci[1] < 0),
            }
        result["uniform_logloss"] = float(uni.mean())
        result["scores"] = scores
        result["status"] = "decision" if len(test) >= DECISION else "first reading"
    OUT.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
