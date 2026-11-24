"""Share of contracts modified: units must match on both sides."""

from tender_model.change_share import (
    bh_reject,
    canon_pub,
    exact_interval,
    share_table,
    sole_winner,
    two_sided_p,
)


def test_padded_and_unpadded_numbers_match():
    assert canon_pub("000082-2022") == canon_pub("82-2022") == "82-2022"
    assert canon_pub(None) is None


def test_lots_won_by_one_firm_count_once():
    # Regression: eForms repeats the winner once per lot, and each repeat
    # was counted as an award, so multi-lot winners had shares too low.
    assert sole_winner([("strabag|ag", False)] * 7) == "strabag|ag"


def test_several_firms_or_consortium_are_not_attributed():
    assert sole_winner([("a|gmbh", False), ("b|gmbh", False)]) is None
    assert sole_winner([("arge x|other", True)]) is None
    assert sole_winner([]) is None


def test_numerator_is_restricted_to_the_firms_own_awards():
    awarded = {"a": {"1-2024", "2-2024", "3-2024", "4-2024"}, "b": {"5-2024"}}
    modified = {"a": {"1-2024", "9-2024"}, "b": {"5-2024"}}
    summary, rows, dropped = share_table(awarded, modified)
    by = {r["key"]: r for r in rows}
    assert by["a"]["modified"] == 1 and by["a"]["awarded"] == 4
    assert dropped == 1
    assert summary["mean"] == 2 / 5


def test_expected_share_follows_the_buyer_mix():
    # Buyer group "db" modifies 2 of 4 awards, "other" 0 of 4: a firm with
    # only db awards is expected at 50% whatever it does itself.
    awarded = {
        "x": {"1-2024", "2-2024"},
        "y": {"3-2024", "4-2024"},
        "z": {"5-2024", "6-2024", "7-2024", "8-2024"},
    }
    modified = {"x": {"1-2024", "2-2024"}}
    group = {"1-2024": "db", "2-2024": "db", "3-2024": "db", "4-2024": "db"}
    summary, rows, _ = share_table(awarded, modified, group)
    by = {r["key"]: r for r in rows}
    assert summary["group_rates"] == {"db": 0.5, "other": 0.0}
    assert by["x"]["expected"] == by["y"]["expected"] == 0.5
    assert by["z"]["expected"] == 0.0
    assert by["x"]["group_shares"] == {"db": 1.0, "other": 0.0}


def test_zero_of_many_at_a_low_rate_is_not_below():
    # Regression: 0 of 255 at an expected 0.7% happens 17% of the time by
    # chance, yet the shrunk interval called it "below".
    assert two_sided_p(0, 255, 0.007) > 0.3


def test_verdicts_need_the_test_to_survive_the_correction():
    pubs = [f"{i}-2024" for i in range(1000)]
    awarded = {
        "big": set(pubs[:100]),
        "zero": set(pubs[100:300]),
        "tiny": set(pubs[300:305]),
        "rest": set(pubs[305:]),
    }
    # 30 of 100 against an overall rate near 5%: above. 0 of 200: below.
    modified = {"big": set(pubs[:30]), "tiny": set(pubs[300:302]), "rest": set(pubs[305:325])}
    _, rows, _ = share_table(awarded, modified)
    by = {r["key"]: r for r in rows}
    assert by["big"]["verdict"] == "above"
    assert by["zero"]["verdict"] == "below"
    assert by["tiny"]["verdict"] == "too_few"


def test_benjamini_hochberg_and_exact_interval():
    assert bh_reject({"a": 0.001, "b": 0.02, "c": 0.5}) == {"a", "b"}
    assert bh_reject({"a": 0.04, "b": 0.5, "c": 0.6}) == set()
    lo, hi = exact_interval(0, 100)
    assert lo == 0.0 and 0.03 < hi < 0.04
