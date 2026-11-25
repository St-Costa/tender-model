"""German buyer rules (synthetic names)."""

from tender_model.de_buyers import buyer_grade, buyer_key, is_deutsche_bahn


def test_one_definition_of_deutsche_bahn():
    # Regression: three scripts used three tests; "DB InfraGO" via its
    # purchasing unit was DB in one and not in another.
    for name in (
        "DB Netz AG (Bukr 16)",
        "Deutsche Bahn AG",
        "InfraGO AG",
        "DB InfraGO AG - Beschaffung Infrastruktur",
        "db station&service ag",
    ):
        assert is_deutsche_bahn(name), name
    assert not is_deutsche_bahn("Stadt Dortmund")
    assert not is_deutsche_bahn(None)


def test_buyer_key_ignores_booking_codes_and_units():
    assert buyer_key("DB Netz AG (Bukr 16)") == buyer_key("DB Netz AG")
    assert buyer_key("Bezeichnung: Stadt Essen") == buyer_key("Stadt Essen")
    assert buyer_key("DB InfraGO AG – Geschäftsbereich Fahrweg") == buyer_key("DB InfraGO AG")


def test_buyer_grades():
    assert buyer_grade("Stadt Essen", "Stadt Essen") == "exact"
    assert buyer_grade("Landratsamt Oberhavel", "Landkreis Oberhavel") == "alias"
    assert buyer_grade("DB Netz AG", "DB InfraGO AG") == "db_group"
    # The data-entry error found in step 0: a different authority.
    assert (
        buyer_grade("EWN Entsorgungswerk für Nuklearanlagen", "Landkreis Oberhavel") == "mismatch"
    )
    assert buyer_grade(None, "Stadt Essen") == "missing"
