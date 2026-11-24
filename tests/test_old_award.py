"""Tests for the pre-eForms (R2.0.9) award parser (fixture XML, no network)."""

from pathlib import Path

from tender_model.old_award import follow_old, kind_of, oj_to_pub, parse_f20, parse_old_award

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


def test_f20_is_a_modification_not_an_award():
    # Regression: F20 counted as an award form, so 20,199 modification
    # notices entered the 2022-2023 denominator as awards.
    assert kind_of("F20_2014") == "modification"
    assert kind_of("F15_2014") == "notice"
    assert kind_of("F03_2014") == "award"


def test_f20_modification_fields():
    out = parse_f20((FIX / "old_f20.xml").read_bytes())
    assert out["pub"] == "343243-2022"
    assert out["link"] == "181842-2019"
    assert out["buyer"] == "DB Netz AG"
    assert out["cause"] == "unforeseen"
    assert out["contractors"] == ["Implenia Spezialtiefbau GmbH", "Hochtief Infrastructure GmbH"]
    assert (out["value_before"], out["value_after"]) == (397746221.79, 401713998.08)
    assert "Bohrpfähle" in out["text"]


def test_oj_number_maps_to_publication_number():
    assert oj_to_pub("2019/S 076-181842") == "181842-2019"
    assert oj_to_pub("2022/S 121-005243") == "005243-2022"
    assert oj_to_pub("garbage") is None


def test_old_chain_goes_from_modification_to_award():
    parsed = {
        "1-2020": {"kind": "award"},
        "2-2022": {"kind": "modification", "oj_refs": ["2020/S 001-000001"]},
        "3-2023": {"kind": "modification", "oj_refs": ["2022/S 010-000002"]},
        "4-2019": {"kind": "notice", "oj_self": ["2019/S 050-000004"]},
        "5-2023": {"kind": "modification", "oj_refs": ["2023/S 001-000005"]},
    }
    oj_to_award = {"2019/S 050-000004": ["1-2020"]}
    assert follow_old("3-2023", parsed, oj_to_award) == ("1-2020", "via_modification")
    assert follow_old("4-2019", parsed, oj_to_award) == ("1-2020", "via_notice")
    assert follow_old("5-2023", parsed, oj_to_award) == (None, "link_cycle")
    assert follow_old("9-2021", parsed, oj_to_award) == (None, "not_fetched")


def test_f20_additional_works_tag():
    # Regression: only the misspelt ADDITIONNAL_NEED was read, so 15,857
    # additional-works modifications had cause "unknown".
    xml = (FIX / "old_f20.xml").read_bytes()
    for tag in (b"ADDITIONAL_NEED", b"ADDITIONNAL_NEED"):
        alt = xml.replace(b"UNFORESEEN_CIRCUMSTANCE", tag)
        assert parse_f20(alt)["cause"] == "additional_works"
