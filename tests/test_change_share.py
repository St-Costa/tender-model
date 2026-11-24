"""Share of contracts modified: units must match on both sides."""

from tender_model.change_share import canon_pub, share_table, sole_winner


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
    prior, rows, dropped = share_table(awarded, modified, strength=10)
    by = {r["key"]: r for r in rows}
    assert by["a"]["modified"] == 1 and by["a"]["awarded"] == 4
    assert dropped == 1
    assert prior["mean"] == 2 / 5
    for r in rows:
        assert 0 <= r["ci95"][0] <= r["share_shrunk"] <= r["ci95"][1] <= 1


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
    prior, rows, _ = share_table(awarded, modified, group)
    by = {r["key"]: r for r in rows}
    assert prior["group_rates"] == {"db": 0.5, "other": 0.0}
    assert by["x"]["expected"] == by["y"]["expected"] == 0.5
    assert by["z"]["expected"] == 0.0
    assert by["x"]["group_shares"] == {"db": 1.0, "other": 0.0}


def test_verdict_needs_the_interval_to_exclude_the_expected_share():
    # 40 of 100 db awards modified against a db rate of about 20%: above.
    # A firm with 1 of 2 at the same rate: too little data, as expected.
    pubs = [f"{i}-2024" for i in range(300)]
    awarded = {"big": set(pubs[:100]), "rest": set(pubs[100:298]), "tiny": set(pubs[298:])}
    modified = {"big": set(pubs[:40]), "rest": set(pubs[100:121]), "tiny": {pubs[298]}}
    group = {p: "db" for p in pubs}
    _, rows, _ = share_table(awarded, modified, group)
    by = {r["key"]: r for r in rows}
    assert by["big"]["verdict"] == "above"
    assert by["rest"]["verdict"] == "below"
    assert by["tiny"]["verdict"] == "as_expected"
