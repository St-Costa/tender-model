"""Tests for the multi-lot XML parser (fixture XML, no network)."""

from pathlib import Path

from tender_model.multilot import norm_org, parse_lots

SAMPLE = (Path(__file__).parent / "fixtures" / "multilot_sample.xml").read_bytes()


def test_parse_resolves_chain():
    orgs, ts = parse_lots(SAMPLE)
    assert orgs["ORG-1"]["name"] == "Alpha AB"
    assert orgs["ORG-2"]["company_id"] == "556000-0002"
    assert len(ts) == 2
    assert ts[0]["lot_id"] == "LOT-1" and ts[0]["org_id"] == "ORG-1"
    assert ts[1]["org_id"] == "ORG-2"


def test_norm_org():
    assert norm_org("556000-0002") == "5560000002"
    assert norm_org("5560000002") == "5560000002"
    assert norm_org(None) is None
