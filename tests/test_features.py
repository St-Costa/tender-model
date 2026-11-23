"""Tests for tender features v2 (no DB needed)."""

from tender_model.features import FEATURE_NAMES, build_profiles, featurize, nuts_dist


def sample_records():
    return [
        {
            "tenderers": ["alpha", "beta"],
            "winner": "alpha",
            "cpv": "45210000",
            "nuts": "SE110",
            "buyer": "Trafikverket Myndighet",
            "value": 10_000_000.0,
            "criterion": "price",
        },
        {
            "tenderers": ["alpha", "gamma"],
            "winner": "gamma",
            "cpv": "45210000",
            "nuts": "SE110",
            "buyer": "Trafikverket Myndighet",
            "value": 12_000_000.0,
            "criterion": "quality",
        },
        {
            "tenderers": ["beta", "gamma"],
            "winner": "beta",
            "cpv": "45300000",
            "nuts": "SE232",
            "buyer": "Other AB",
            "value": 100_000_000.0,
            "criterion": "price",
        },
    ]


def test_nuts_dist():
    assert nuts_dist("SE110", "SE110") == 0.0
    assert nuts_dist("SE110", "SE111") == 1.0  # same NUTS2 SE11
    assert nuts_dist("SE110", "SE121") == 2.0  # SE12x is a different NUTS2
    assert nuts_dist("SE110", "SE232") == 3.0  # different NUTS1 (SE1 vs SE2)
    assert nuts_dist("SE110", None) == 2.0


def test_profiles_and_featurize():
    profs = build_profiles(sample_records())
    assert profs["alpha"].modal_nuts == "SE110"
    t = {
        "tenderers": ["alpha", "beta"],
        "cpv": "45210000",
        "nuts": "SE110",
        "buyer": "Trafikverket Myndighet",
        "value": 11_000_000.0,
        "criterion": "quality",
    }
    f = featurize(t, "alpha", profs)
    assert len(f) == len(FEATURE_NAMES) == 5
    assert f[0] == 1.0 and f[1] == 0.0 and f[2] > 0
    assert f[3] == 1.0  # Trafikverket x quality
    assert f[4] == profs["beta"].size_z  # only other bidder
    assert featurize(t, "nobody", profs)[0] == 0.0
