"""When a lead "just won": dated by the award notice, not the decision."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_call_list as CL  # noqa: E402


def _win(decided, published):
    return {
        "id": "1-2026",
        "winner": "a",
        "buyer_name": "Kommun",
        "decided": decided,
        "published": published,
    }


def test_win_is_dated_by_publication():
    # Regression: a win decided 24 Sep and published 13 Nov read "24 Sep",
    # 60 days old, so "just won" expired the week the news came out.
    w = CL.last_wins([_win("2026-09-24", "2026-11-13")])["a"]
    assert w["date_text"] == "13 Nov"
    assert w["days_ago"] == (CL.DATA_END - CL.dt.date(2026, 11, 13)).days


def test_decision_date_when_publication_unknown():
    assert CL.last_wins([_win("2026-09-24", None)])["a"]["date_text"] == "24 Sep"


def test_most_recent_announcement_wins():
    older = _win("2026-10-30", "2026-11-02")
    newer = dict(_win("2026-09-24", "2026-11-13"), id="2-2026")
    assert CL.last_wins([older, newer])["a"]["date_text"] == "13 Nov"
