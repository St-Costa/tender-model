"""Tests for the pre-eForms (R2.0.9) award parser (fixture XML, no network)."""

from pathlib import Path

from tender_model.old_award import kind_of, parse_old_award

FIX = Path(__file__).parent / "fixtures"


def test_f03_award_contractor_value_tenders():
    out = parse_old_award((FIX / "old_f03.xml").read_bytes())
    assert out["form"] == "F03_2014"
    assert out["kind"] == "award"
    assert out["doc_id"] == "999999-2021"
    assert [c["officialname"] for c in out["contractors"]] == ["Muster Bau GmbH"]
    assert out["contractors"][0]["town"] == "Berlin"
    assert out["contractors"][0]["postal_code"] == "10115"
    assert out["val_totals"] == [("VAL_TOTAL", 63697.87, "EUR")]
    assert out["proc_totals"] == [63697.87]
    assert out["n_tenders"] == 5
    assert out["n_awarded"] == 1
    assert out["oj_refs"] == ["2021/S 090-888888"]
    assert out["oj_self"] == ["2021/S 100-999999"]
    assert out["contracting_buyer"] == "Landkreis Oberhavel"


def test_f06_without_contractor_is_award_without_name():
    out = parse_old_award((FIX / "old_f06_no_contractor.xml").read_bytes())
    assert out["kind"] == "award"
    assert out["contractors"] == []
    assert out["n_tenders"] == 2
    assert out["n_awarded"] == 1


def test_f02_notice_has_no_contractor():
    out = parse_old_award((FIX / "old_f02.xml").read_bytes())
    assert out["kind"] == "notice"
    assert out["contractors"] == []
    assert out["n_awarded"] == 0


def test_unsuccessful_lots_carry_no_contractor():
    out = parse_old_award((FIX / "old_f03_unsuccessful.xml").read_bytes())
    assert out["kind"] == "award"
    assert out["contractors"] == []
    assert out["n_unsuccessful"] == 2


def test_kind_of_unknown_form():
    assert kind_of("F99_2014") == "unknown"
    assert kind_of(None) == "unknown"
