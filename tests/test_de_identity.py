"""Tests for German company identity (synthetic names, no network)."""

from tender_model.de_identity import (
    company_key,
    group_contractors,
    is_placeholder_name,
    merge_unclassed,
    normalize_de_name,
)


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


def test_biege_is_a_consortium():
    assert normalize_de_name("BIEGE PA 1.7 BTO c/o Ed. Züblin AG")["consortium"]


def test_consortium_flagged():
    assert normalize_de_name("ARGE Tunnel Nord")["consortium"] is True
    assert normalize_de_name("Bietergemeinschaft Peter Gross / Otto")["consortium"] is True
    assert normalize_de_name("Muster Bau GmbH")["consortium"] is False


def test_form_class_recorded():
    assert normalize_de_name("Muster Bau GmbH")["form_class"] == "gmbh"
    assert normalize_de_name("Muster Bau AG")["form_class"] == "ag"
    assert normalize_de_name("Muster Bau GmbH & Co. KG")["form_class"] == "kg"
    assert normalize_de_name("LEONHARD WEISS GmbH & Co. KG Bauunternehmung")["head"] == (
        "leonhard weiss"
    )


def test_grouping_by_head_and_postcode():
    recs = [
        {"name": "Müller Bau GmbH", "town": "Berlin", "postal_code": "10115"},
        {"name": "Mueller Bau GmbH & Co. KG", "town": "Berlin", "postal_code": "10115"},
        {"name": "Müller Bau AG", "town": "Leipzig", "postal_code": "04109"},
    ]
    groups = group_contractors(recs)
    assert len(groups) == 3  # GmbH, KG and AG stay apart
    berlin = groups[company_key("mueller bau", "gmbh")]
    assert berlin["n"] == 1
    assert berlin["display"] == "Müller Bau GmbH"


def test_branches_share_one_key():
    recs = [
        {"name": "Muster Bau GmbH", "town": "Berlin", "postal_code": "10115"},
        {
            "name": "Muster Bau GmbH, Niederlassung Leipzig",
            "town": "Leipzig",
            "postal_code": "04109",
        },
    ]
    groups = group_contractors(recs)
    assert len(groups) == 1


def test_text_after_the_legal_form_is_not_part_of_the_name():
    # Regression: these split one firm into two, and the half without the
    # modifications was reported as "below expected".
    thg = normalize_de_name("THG Baugesellschaft mbH - Tief-, Hoch- und Ingenieurbau")
    assert (thg["head"], thg["form_class"]) == ("thg baugesellschaft", "gmbh")
    sc = normalize_de_name("Sauter Cumulus GmbH NL Nord- und Mittelhessen")
    assert (sc["head"], sc["form_class"]) == ("sauter cumulus", "gmbh")
    # Regression: Ed. Züblin's modifications sat under an address spelling
    # and a spelled-out legal form, so Züblin itself read "1 of 784".
    for name in ("Ed. Züblin AG, Albstadtweg 3, 70567 Stuttgart", "Ed. Züblin Aktiengesellschaft"):
        z = normalize_de_name(name)
        assert (z["head"], z["form_class"]) == ("ed zueblin", "ag")
    assert normalize_de_name("Siemens AG / Smart Infrastructure")["head"] == "siemens"
    assert normalize_de_name("S+T Fassaden GmbH Tessin")["head"] == "s+t fassaden"
    # The KG composite is one legal form, not a cut point.
    lw = normalize_de_name("LEONHARD WEISS GmbH & Co. KG Bauunternehmung")
    assert (lw["head"], lw["form_class"]) == ("leonhard weiss", "kg")
    # A dash followed by another firm is a joint bid, not a suffix.
    joint = normalize_de_name("Köhler Straßenbau GmbH & Co. KG - C. Schnorpfeil GmbH & Co. KG")
    assert "schnorpfeil" in joint["head"]
    # "NL" only counts as a branch right after a legal form.
    assert normalize_de_name("NL Bau GmbH")["head"] == "nl bau"


def test_unclassed_spelling_joins_the_single_classed_one():
    keys = [
        "hentschke bau|none",
        "hentschke bau|gmbh",
        "strabag|ag",
        "strabag|gmbh",
        "strabag|none",
    ]
    assert merge_unclassed(keys) == {"hentschke bau|none": "hentschke bau|gmbh"}


def test_placeholders_are_not_firms():
    # Regression: "siehe Punkt V.2.3" ranked fourth among contractors.
    for name in (
        "siehe Punkt V.2.3",
        "siehe unter V.2.3.",
        "19FEI40737 – S21; PFA 1.4 – Brücken über die B313",
        "60596/26862 Neubau RB Jungfernheide, VE 12 Innenausbau",
        "",
        None,
    ):
        assert is_placeholder_name(name), name
    for name in ("30°-SOLAR GmbH", "Siemens AG", "Wieland & Schultz GmbH", "Ho-Fa-Lu"):
        assert not is_placeholder_name(name), name
