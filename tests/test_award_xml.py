"""Tests for award XML parsing (fixture XML, no network)."""

from pathlib import Path

from tender_model.award_xml import parse_award, publication_date

SAMPLE = (Path(__file__).parent / "fixtures" / "award_sample.xml").read_bytes()


def test_parse_award_flags_and_criteria():
    out = parse_award(SAMPLE)
    assert out["env"] is True
    assert set(out["lots"]["LOT-1"]) == {"quality"}


def test_publication_date_is_the_day_the_notice_went_public():
    xml = (
        b'<ContractAwardNotice xmlns:efbc="urn:efbc" xmlns:cbc="urn:cbc">'
        b"<cbc:AwardDate>2026-09-24+02:00</cbc:AwardDate>"
        b"<efbc:PublicationDate>2026-11-13+01:00</efbc:PublicationDate>"
        b"</ContractAwardNotice>"
    )
    assert publication_date(xml) == "2026-11-13"
    assert publication_date(b"<Notice/>") is None
