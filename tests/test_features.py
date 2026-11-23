"""Tests for tender features (no DB needed)."""

from tender_model.features import build_profiles, featurize


def sample_records():
    return [
        {
            "tenderers": ["alpha", "beta"],
            "winner": "alpha",
            "cpv": "45210000",
            "nuts": "SE110",
            "buyer": "Trafikverket Myndighet",
            "value": 10_000_000.0,
        },
        {
            "tenderers": ["alpha", "gamma"],
            "winner": "gamma",
            "cpv": "45210000",
            "nuts": "SE110",
            "buyer": "Trafikverket Myndighet",
            "value": 12_000_000.0,
        },
        {
            "tenderers": ["beta", "gamma"],
            "winner": "beta",
            "cpv": "45300000",
            "nuts": "SE232",
            "buyer": "Other AB",
            "value": 100_000_000.0,
        },
    ]


def test_profiles_and_featurize():
    profs = build_profiles(sample_records())
    assert profs["alpha"].modal_cpv4 == "4521"
    assert profs["alpha"].modal_nuts == "SE110"
    # Same CPV + home + buyer history + close size => all features active.
    t = {
        "cpv": "45210000",
        "nuts": "SE110",
        "buyer": "Trafikverket Myndighet",
        "value": 11_000_000.0,
    }
    f = featurize(t, "alpha", profs)
    assert f[0] == 1.0 and f[1] == 1.0 and f[2] > 0 and f[3] > -0.5
    assert len(f) == 6
    # Unknown firm => zeros, never crashes.
    assert featurize(t, "nobody", profs) == [0.0] * 6
    # Missing value => size feature 0.
    t2 = dict(t, value=None)
    assert featurize(t2, "alpha", profs)[3] == 0.0
