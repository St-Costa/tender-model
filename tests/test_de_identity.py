"""Tests for German company identity (synthetic names, no network)."""

from tender_model.de_identity import company_key, group_contractors, normalize_de_name


def test_legal_forms_stripped():
    assert normalize_de_name("Muster Bau GmbH")["head"] == "muster bau"
    assert normalize_de_name("Muster Bau GmbH & Co. KG")["head"] == "muster bau"
    assert normalize_de_name("Muster Bau GMBH & CO KG")["head"] == "muster bau"
    assert normalize_de_name("Muster Bau AG")["head"] == "muster bau"
    assert normalize_de_name("Leonhard Weiss GmbH & Co. KG")["head"] == "leonhard weiss"


def test_umlauts_transliterated():
    a = normalize_de_name("Müller Bau GmbH")["head"]
    b = normalize_de_name("Mueller Bau GmbH")["head"]
    assert a == b == "mueller bau"
    assert normalize_de_name("Straße Bau")["head"] == "strasse bau"


def test_branch_split_off():
    out = normalize_de_name("Strabag AG, Niederlassung Leipzig")
    assert out["head"] == "strabag"
    assert out["branch"] is not None and "leipzig" in out["branch"]


def test_consortium_flagged():
    assert normalize_de_name("ARGE Tunnel Nord")["consortium"] is True
    assert normalize_de_name("Bietergemeinschaft Peter Gross / Otto")["consortium"] is True
    assert normalize_de_name("Muster Bau GmbH")["consortium"] is False


def test_grouping_by_head_and_postcode():
    recs = [
        {"name": "Müller Bau GmbH", "town": "Berlin", "postal_code": "10115"},
        {"name": "Mueller Bau GmbH & Co. KG", "town": "Berlin", "postal_code": "10115"},
        {
            "name": "Müller Bau GmbH, Niederlassung Leipzig",
            "town": "Leipzig",
            "postal_code": "04109",
        },
    ]
    groups = group_contractors(recs)
    assert len(groups) == 2
    berlin = groups[company_key("mueller bau", "10115")]
    assert berlin["n"] == 2
    assert berlin["display"] == "Müller Bau GmbH"
