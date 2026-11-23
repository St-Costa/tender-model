"""Tests for TED API helpers (no network: _post is mocked)."""

import json

import tender_model.ted_api as api


def test_vals_flattens_language_dict():
    assert api.vals({"k": {"swe": ["a", "b"], "eng": ["c"]}}, "k") == ["a", "b", "c"]


def test_vals_handles_missing_scalar_and_list():
    assert api.vals({}, "k") == []
    assert api.vals({"k": "x"}, "k") == ["x"]
    assert api.vals({"k": ["x", "y"]}, "k") == ["x", "y"]


def test_build_award_query_contains_filters():
    q = api.build_award_query("SWE", "20250101", "20251231")
    assert "buyer-country=SWE" in q
    assert "classification-cpv=45*" in q
    assert "20250101" in q and "20251231" in q


def test_fetch_notices_paginates_and_strips_links(tmp_path, monkeypatch):
    pages = [
        {
            "notices": [{"publication-number": "1", "links": {"self": "x"}}],
            "iterationNextToken": "t2",
        },
        {"notices": [{"publication-number": "2"}], "iterationNextToken": None},
    ]
    calls = {"n": 0}

    def fake_post(body):
        out = pages[calls["n"]]
        calls["n"] += 1
        if calls["n"] == 1:
            assert body["limit"] == 250
            assert "iterationNextToken" not in body
        return out

    monkeypatch.setattr(api, "_post", fake_post)
    monkeypatch.setattr(api, "PAUSE_SECONDS", 0)
    import time

    monkeypatch.setattr(time, "sleep", lambda s: None)

    out = tmp_path / "raw.json"
    n = api.fetch_notices("q", out, max_results=10, fields=["publication-number"], pause=0)
    assert n == 2
    data = json.loads(out.read_text())
    assert [d["publication-number"] for d in data] == ["1", "2"]
    assert all("links" not in d for d in data)
