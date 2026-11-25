"""German change-order leads: buyer rates from mature contracts, classes."""

from tender_model.change_leads import (
    buyer_rates,
    contractor_leads,
    lead_averages,
    lead_class,
    lead_order,
)


def test_buyer_rate_uses_mature_contracts_only():
    # A 2025 contract had no time to change: it must not lower the rate.
    awards = {
        "1-2022": ("2022", "db", "deutsche_bahn"),
        "2-2022": ("2022", "db", "deutsche_bahn"),
        "3-2025": ("2025", "db", "deutsche_bahn"),
    }
    rates, g_rate, n_b = buyer_rates(awards, {"1-2022", "2-2022"}, {"2022", "2023"}, prior=0)
    assert rates["db"] == 1.0 and n_b["db"] == 2 and g_rate["deutsche_bahn"] == 1.0


def test_small_buyer_is_pulled_to_its_group():
    awards = {f"{i}-2022": ("2022", "big", "other") for i in range(100)}
    awards["x-2022"] = ("2022", "small", "other")
    reached = {f"{i}-2022" for i in range(10)} | {"x-2022"}
    rates, _, _ = buyer_rates(awards, reached, {"2022"}, prior=20)
    assert 0.1 < rates["small"] < 0.2  # one of one, but only one contract


def test_classes():
    assert lead_class(3, 1.5) == "hot"
    assert lead_class(3, 0.2) == "warm"
    assert lead_class(0, 2.0) == "warm"
    assert lead_class(0, 0.0) == "cold"


def test_expected_changes_come_from_open_contracts_and_their_buyers():
    awards = {
        "1-2022": ("2022", "db", "deutsche_bahn"),
        "2-2024": ("2024", "db", "deutsche_bahn"),
        "3-2025": ("2025", "db", "deutsche_bahn"),
        "4-2025": ("2025", "town", "other"),
    }
    rates = {"db": 0.4, "town": 0.02}
    rows = contractor_leads(
        {"a": {"1-2022", "2-2024", "3-2025"}, "b": {"4-2025"}},
        awards,
        rates,
        {"2024", "2025"},
        {"a": 5},
    )
    by = {r["key"]: r for r in rows}
    assert by["a"]["open_contracts"] == 2 and by["a"]["expected"] == 0.8
    assert by["a"]["class"] == "warm" and by["a"]["main_buyer"] == "db"
    assert by["b"]["class"] == "cold"
    assert rows[0]["key"] == "a"


def test_listed_contracts_high_change_buyers_first_then_newest():
    # Rates differ by a few points among Deutsche Bahn units: ordering by
    # rate put a 2019 contract above four of October 2026.
    awards = {
        "1-2025": ("2025", "netz", "deutsche_bahn"),
        "2-2026": ("2026", "infrago", "deutsche_bahn"),
        "3-2026": ("2026", "town", "other"),
    }
    dates = {
        "1-2025": {"decided": "2019-03-29"},
        "2-2026": {"decided": "2026-10-13", "start": "2027-05-07"},
        "3-2026": {"decided": "2026-11-01"},
    }
    rows = contractor_leads(
        {"a": set(awards)},
        awards,
        {"netz": 0.49, "infrago": 0.45, "town": 0.02},
        {"2025", "2026"},
        {},
        dates,
    )
    assert [c["pub"] for c in rows[0]["contracts"]] == ["2-2026", "1-2025", "3-2026"]


def test_finished_contracts_are_not_open():
    awards = {"1-2025": ("2025", "db", "deutsche_bahn"), "2-2026": ("2026", "db", "deutsche_bahn")}
    dates = {"1-2025": {"end": "2025-12-31"}, "2-2026": {"end": "2027-06-30"}}
    rows = contractor_leads(
        {"a": set(awards)}, awards, {"db": 0.5}, {"2025", "2026"}, {}, dates, "2026-11-20"
    )
    assert rows[0]["open_contracts"] == 1 and rows[0]["expected"] == 0.5


def test_averages_over_hot_and_warm_leads_only():
    rows = [
        {"class": "hot", "recent_changes": 30, "open_contracts": 10, "expected": 4.0},
        {"class": "warm", "recent_changes": 0, "open_contracts": 10, "expected": 2.0},
        {"class": "cold", "recent_changes": 0, "open_contracts": 50, "expected": 0.1},
    ]
    assert lead_averages(rows) == {"recent_changes": 15.0, "likely_share": 0.3}


def test_leads_ranked_by_change_orders_within_class():
    rows = [
        {"class": "warm", "recent_changes": 0, "open_contracts": 31, "expected": 2.5},
        {"class": "hot", "recent_changes": 50, "open_contracts": 36, "expected": 16.0},
        {"class": "warm", "recent_changes": 37, "open_contracts": 2, "expected": 0.6},
        {"class": "hot", "recent_changes": 301, "open_contracts": 92, "expected": 16.0},
    ]
    rows.sort(key=lead_order)
    assert [(r["class"], r["recent_changes"]) for r in rows] == [
        ("hot", 301),
        ("hot", 50),
        ("warm", 37),
        ("warm", 0),
    ]
