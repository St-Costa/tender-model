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


def _notice(**extra):
    base = {
        "publication-number": "100-2025",
        "result-lot-identifier": ["LOT-1", "LOT-2"],
        "buyer-name": {"swe": ["Kommunen"]},
    }
    return base | extra


def test_recover_notice_assigns_winner_by_org_number():
    from tender_model.multilot import recover_notice

    stats: dict[str, int] = {}
    lots = recover_notice(
        _notice(**{"winner-name": ["Someone Else AB"], "winner-identifier": ["556000-0002"]}),
        SAMPLE,
        stats,
    )
    assert len(lots) == 1
    lot = lots[0]
    assert lot["publication_number"] == "100-2025#LOT-1"
    assert lot["tenderers"] == ["alpha", "beta"]
    assert lot["winner"] == "beta"
    assert lot["org_ids"] == {"alpha": "5560000001", "beta": "556000-0002"}
    assert lot["raw_names"] == {"alpha": "Alpha AB", "beta": "Beta AB"}
    assert lot["estimate"] is None
    assert stats == {"lots": 1}


def test_recover_notice_drops_ambiguous_winner():
    from tender_model.multilot import recover_notice

    stats: dict[str, int] = {}
    lots = recover_notice(_notice(**{"winner-name": ["Alpha AB", "Beta AB"]}), SAMPLE, stats)
    assert lots == []
    assert stats == {"ambiguous_winner": 1}
