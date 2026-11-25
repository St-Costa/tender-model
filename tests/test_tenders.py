"""Tests for the usable-tender filter (encodes docs/data/ted.md)."""

import pytest

from tender_model.tenders import (
    contract_value,
    is_usable,
    normalize_name,
    notice_year,
    parse_usable,
    usable_reason,
)

BASE = {
    "publication-number": "123-2025",
    "result-lot-identifier": ["LOT-1"],
    "framework-agreement-lot": ["none"],
    "organisation-name-tenderer": ["Peab Sverige AB", "NCC Sverige AB", "Skanska Sverige AB"],
    "winner-name": ["Peab Sverige AB"],
    "received-submissions-type-code": ["tenders"],
    "received-submissions-type-val": ["3"],
    "tender-value": ["10000000"],
    "buyer-name": ["Trafikverket"],
    "classification-cpv": ["45210000"],
    "award-criterion-type-lot": ["price"],
    "place-of-performance": ["SE11"],
}


def test_normalize_name_strips_suffixes():
    assert normalize_name("Peab Sverige AB") == "peab sverige"
    assert normalize_name("Foo Aktiebolag (publ)") == "foo"


def test_usable_base_case():
    assert is_usable(BASE) is True
    assert usable_reason(BASE) is None
    t = parse_usable(BASE)
    assert t["winner"] == "peab sverige"
    assert t["n_bidders"] == 3
    assert t["value"] == 10000000.0


def test_notice_year_handles_recovered_lots():
    assert notice_year("3594-2025") == "2025"
    assert notice_year("3594-2025#LOT-1") == "2025"
    assert notice_year("98875-2024#LOT-12") == "2024"


def test_rejects_framework_multilot_and_bad_winner():
    fw = dict(BASE, **{"framework-agreement-lot": ["framework"]})
    assert usable_reason(fw) == "framework"
    multi = dict(BASE, **{"result-lot-identifier": ["A", "B"]})
    assert usable_reason(multi) == "multi-lot"
    nowin = dict(BASE, **{"winner-name": ["Someone Else AB"]})
    assert usable_reason(nowin) == "winner-not-tenderer"


def test_count_tolerance_pm1():
    off_by_one = dict(
        BASE,
        **{
            "organisation-name-tenderer": ["A AB", "B AB"],
            "winner-name": ["A AB"],
            "received-submissions-type-code": ["tenders"],
            "received-submissions-type-val": ["3"],
        },
    )
    assert is_usable(off_by_one) is True
    off_by_two = dict(off_by_one, **{"received-submissions-type-val": ["4"]})
    assert usable_reason(off_by_two) == "count-mismatch"


def test_contract_value_skips_placeholders():
    assert (
        contract_value({"tender-value": ["0.01"], "estimated-value-proc": ["5000000"]}) == 5000000.0
    )
    assert contract_value({"tender-value": ["0"]}) is None


def test_parse_usable_raises_with_reason():
    with pytest.raises(ValueError, match="framework"):
        parse_usable(dict(BASE, **{"framework-agreement-lot": ["framework"]}))


def test_split_lot_values_shares_the_notice_value_among_its_lots():
    from tender_model.tenders import split_lot_values

    rows = [
        {"id": "1-2026#LOT-1", "value": 90e6},
        {"id": "1-2026#LOT-2", "value": 90e6},
        {"id": "2-2026", "value": 50e6},
        {"id": "3-2026#LOT-1", "value": None},
        {"id": "3-2026#LOT-2", "value": None},
    ]
    split_lot_values(rows)
    assert [r["value"] for r in rows] == [45e6, 45e6, 50e6, None, None]
