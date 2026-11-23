"""Tests for the iXBRL parser (fixture filing, no network)."""

from pathlib import Path

from tender_model.ixbrl import parse_financials

FILING = (Path(__file__).parent / "fixtures" / "ixbrl_sample.html").read_bytes()


def test_parse_financials_picks_full_year():
    out = parse_financials(FILING)
    assert out["turnover"] == 12345000.0
    assert out["employees"] == 42.0


def test_parse_financials_missing_is_none():
    assert parse_financials(b"<html/>") == {"turnover": None, "employees": None}
