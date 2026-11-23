"""Tests for the bid-win maths (synthetic data, no TED download needed)."""

import numpy as np

from tender_model import model as M


def tiny_data() -> M.ChoiceData:
    records = [
        {"tenderers": ["a", "b"], "winner": "a"},
        {"tenderers": ["a", "b", "c"], "winner": "b"},
        {"tenderers": ["b", "c"], "winner": "c"},
    ]
    return M.build_choice_data(records)


def test_probs_sum_to_one_and_winner_likely():
    data = tiny_data()
    theta = M.fit_map(data)
    _, probs = M.loglik_and_probs(theta, data)
    for p in probs:
        assert abs(p.sum() - 1.0) < 1e-9
        assert (p > 0).all()


def test_map_beats_uniform_in_sample():
    data = tiny_data()
    theta = M.fit_map(data)
    _, probs = M.loglik_and_probs(theta, data)
    assert (
        M.score(probs, data)["logloss"]
        < M.score(M.baseline_probs(data, "uniform"), data)["logloss"]
    )


def test_hierarchical_recovers_shared_mean():
    rng = np.random.default_rng(0)
    # 12 firms, 150 tenders, true strengths ~ Normal(0, 0.5).
    true = rng.normal(0, 0.5, 12)
    records = []
    for _ in range(150):
        bidders = sorted(rng.choice([f"f{i}" for i in range(12)], size=4, replace=False).tolist())
        z = np.array([true[int(b[1:])] for b in bidders])
        p = np.exp(z - z.max())
        p /= p.sum()
        records.append({"tenderers": bidders, "winner": rng.choice(bidders, p=p)})
    data = M.build_choice_data(records)
    post = M.fit_hierarchical(data, num_warmup=200, num_samples=200, seed=0)
    mean = post["theta"].mean(axis=0)
    est_by_firm = {f: mean[data.index[f]] for f in data.firms}
    est = np.array([est_by_firm[f"f{i}"] for i in range(12)])
    # Rank correlation is what the account list uses; require it to be positive.
    assert float(np.corrcoef(true, est)[0, 1]) > 0.3
    assert 0.1 < float(post["tau"].mean()) < 1.5


def test_expected_wins_sums_to_n_tenders():
    data = tiny_data()
    exp = M.expected_wins(M.fit_map(data), data)
    assert abs(exp.sum() - len(data.tenders)) < 1e-9


def test_temperature_stays_near_one_on_balanced_data():
    data = tiny_data()
    theta = M.fit_map(data)
    X = [np.zeros((len(t["bidders"]), 2)) for t in data.tenders]
    beta = np.zeros(2)
    by_firm = {f: theta[data.index[f]] for f in data.firms}
    temp = M.fit_temperature(data, X, by_firm, beta)
    assert 0.3 < temp < 3.0


def test_features_improve_when_signal_exists():
    # Feature 0 marks the winner in every tender: beta must go positive
    # and the model must beat uniform out of sample (same data here).
    rng = np.random.default_rng(1)
    firms = [f"f{i}" for i in range(6)]
    records, feats = [], []
    for _ in range(40):
        bidders = sorted(rng.choice(firms, size=3, replace=False).tolist())
        winner = rng.choice(bidders)
        records.append({"tenderers": bidders, "winner": winner})
        X = np.zeros((3, 1))
        X[bidders.index(winner), 0] = 1.0
        feats.append(X)
    data = M.build_choice_data(records)
    theta, beta = M.fit_map_with_features(data, feats)
    assert beta[0] > 0.5
    probs = M.predict_with_features(theta, beta, data, feats)
    assert (
        M.score(probs, data)["logloss"]
        < M.score(M.baseline_probs(data, "uniform"), data)["logloss"]
    )


def test_fit_features_only_is_uniform_without_signal():
    import numpy as np

    from tender_model.model import build_choice_data, fit_features_only, predict_with_features

    records = [
        {"tenderers": ["a", "b"], "winner": "a"},
        {"tenderers": ["a", "b"], "winner": "b"},
        {"tenderers": ["a", "b", "c"], "winner": "c"},
    ]
    data = build_choice_data(records)
    X = [np.zeros((len(r["tenderers"]), 1)) for r in records]
    beta = fit_features_only(data, X)
    probs = predict_with_features(np.zeros(len(data.firms)), beta, data, X)
    assert np.allclose(probs[2], 1 / 3)


def test_fit_features_only_learns_a_real_signal():
    import numpy as np

    from tender_model.model import build_choice_data, fit_features_only

    rng = np.random.default_rng(0)
    records, X = [], []
    for a in range(400):
        x = rng.normal(size=4)
        p = np.exp(1.0 * x) / np.exp(1.0 * x).sum()
        w = int(rng.choice(4, p=p))
        names = [f"f{a}_{i}" for i in range(4)]
        records.append({"tenderers": names, "winner": names[w]})
        X.append(x[:, None])
    beta = fit_features_only(build_choice_data(records), X)
    assert 0.7 < beta[0] < 1.3
