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


def ordinary_firms(n_firms=50, n_awards=20, modified_each=1):
    awarded, modified, i = {}, {}, 0
    for f in range(n_firms):
        pubs = [f"{i + j}-2024" for j in range(n_awards)]
        i += n_awards
        awarded[f"f{f}"] = set(pubs)
        modified[f"f{f}"] = set(pubs[:modified_each])
    return awarded, modified, i


def test_verdicts_need_the_test_to_survive_the_correction():
    awarded, modified, i = ordinary_firms()
    # The dispersion is estimated from all tested firms, outliers included,
    # which makes the test conservative: "zero" needs 600 awards, not 200.
    pubs = [f"{i + j}-2024" for j in range(800)]
    awarded |= {"big": set(pubs[:100]), "zero": set(pubs[100:700]), "tiny": set(pubs[700:705])}
    modified |= {"big": set(pubs[:30]), "tiny": set(pubs[700:702])}
    summary, rows, _ = share_table(awarded, modified)
    by = {r["key"]: r for r in rows}
    assert by["big"]["verdict"] == "above"
    assert by["zero"]["verdict"] == "below"
    assert by["tiny"]["verdict"] == "too_few"
    assert by["f0"]["verdict"] == "as_expected"


def test_clustered_counts_widen_the_test():
    # Firms that are modified in clusters (0 or 4 of 20) are overdispersed:
    # a firm at 6 of 20, unusual under a plain binomial, is not flagged.
    awarded, modified, i = ordinary_firms(modified_each=0)
    for f in range(0, 50, 5):
        modified[f"f{f}"] = set(sorted(awarded[f"f{f}"])[:4])
    pubs = [f"{i + j}-2024" for j in range(20)]
    awarded["odd"], modified["odd"] = set(pubs), set(pubs[:6])
    summary, rows, _ = share_table(awarded, modified)
    assert summary["dispersion"] > 2
    assert {r["key"]: r for r in rows}["odd"]["verdict"] == "as_expected"
    assert two_sided_p(6, 20, 0.09) < 0.05  # it would have been flagged at phi = 1


def test_buyer_expectation_leaves_the_firm_out():
    # Buyer B modifies 5 of 10 awards, all from firm x. Left out, B's other
    # awards (none) fall back on the group rate, so x is not "explained" by
    # a buyer rate that x itself produced.
    awarded = {"x": {f"{j}-2024" for j in range(10)}, "y": {f"{j}-2024" for j in range(10, 30)}}
    modified = {"x": {f"{j}-2024" for j in range(5)}}
    buyer = {f"{j}-2024": "B" for j in range(10)} | {f"{j}-2024": "C" for j in range(10, 30)}
    summary, rows, _ = share_table(awarded, modified, buyer=buyer, min_awards=5)
    by = {r["key"]: r for r in rows}
    assert summary["expectation"] == "buyer"
    # Neither firm's expectation comes from its own record: each is the only
    # firm of its buyer, so both fall back on the group rate.
    assert by["x"]["expected"] == by["y"]["expected"] == round(5 / 30, 4)


def test_benjamini_hochberg_and_exact_interval():
    assert bh_reject({"a": 0.001, "b": 0.02, "c": 0.5}) == {"a", "b"}
    assert bh_reject({"a": 0.04, "b": 0.5, "c": 0.6}) == set()
    lo, hi = exact_interval(0, 100)
    assert lo == 0.0 and 0.03 < hi < 0.04
