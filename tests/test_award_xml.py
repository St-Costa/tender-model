"""Tests for award XML parsing (fixture XML, no network)."""

from pathlib import Path

from tender_model.award_xml import parse_award

SAMPLE = (Path(__file__).parent / "fixtures" / "award_sample.xml").read_bytes()


def test_parse_award_flags_and_criteria():
    out = parse_award(SAMPLE)
    assert out["env"] is True
    assert set(out["lots"]["LOT-1"]) == {"quality"}
