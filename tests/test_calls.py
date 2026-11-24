"""Call-list rules."""

from tender_model.calls import contrast, match_reason


def bands(w23, b23, w45, b45, w69, b69, w10, b10):
    return {
        "2-3": {"wins": w23, "bids": b23},
        "4-5": {"wins": w45, "bids": b45},
        "6-9": {"wins": w69, "bids": b69},
        "10+": {"wins": w10, "bids": b10},
    }


def test_contrast_said_when_clear():
    assert contrast(bands(4, 10, 2, 15, 0, 15, 0, 6)) == (
        "With up to five bidders it won 6 of 25; with six or more, 0 of 21."
    )


def test_contrast_silent_when_weak_or_thin():
    assert contrast(bands(2, 7, 1, 6, 1, 6, 1, 6)) is None  # 23% vs 17%: not 1.5x
    assert contrast(bands(2, 2, 1, 2, 0, 10, 0, 5)) is None  # only 4 bids with few bidders
    assert contrast(bands(0, 10, 0, 5, 0, 10, 0, 5)) is None  # no win at all


def test_match_reason_prefers_buyer():
    assert match_reason(4, 9, "buildings", "Stockholm") == (
        "it has bid on 4 earlier tenders from this buyer",
        2,
        4,
    )
    assert match_reason(1, 3, "buildings", "Stockholm")[1] == 1
    assert match_reason(1, 2, "buildings", "Stockholm") is None


def test_lead_class():
    from tender_model.calls import lead_class

    assert [lead_class(2), lead_class(1), lead_class(None)] == ["hot", "warm", "cold"]


def test_why_text():
    from tender_model.calls import why_text

    assert why_text(bands(4, 10, 2, 15, 0, 15, 0, 6)) == (
        "Bid on 21 tenders with 6+ competitors and won none. With fewer competitors they win 24%."
    )
    assert why_text(bands(10, 30, 7, 16, 4, 20, 1, 8)) == (
        "Bid on 28 tenders with 6+ competitors and won 5. With fewer competitors they win 37%."
    )
    assert (
        why_text(bands(1, 2, 0, 1, 1, 10, 0, 5))
        == "Bid on 15 tenders with 6+ competitors and won 1."
    )


def test_verdict():
    from tender_model.calls import verdict

    assert verdict(6.7, 0.56) == "crowded"
    assert verdict(1.9, 0.03) == "good"
    assert verdict(5.1, 0.38) == "average"


def test_story_holds():
    from tender_model.calls import story_holds

    assert story_holds(bands(4, 10, 2, 15, 0, 15, 0, 6))  # 24% with fewer, 0% with 6+
    assert not story_holds(bands(1, 10, 2, 9, 3, 7, 1, 3))  # 16% with fewer, 40% with 6+
    assert not story_holds(bands(1, 2, 0, 1, 6, 10, 0, 4))  # 43% with 6+, little else
    assert story_holds(bands(1, 2, 0, 1, 1, 10, 0, 3))  # 8% with 6+, below 1 in 6


def test_fit_text():
    from tender_model.calls import fit_text

    assert fit_text(74, 22, 2.9) == "74 public tenders since 2024 (about 26 a year); lost 52."


def test_opener_mentions_the_buyer_when_known():
    from tender_model.calls import opener

    assert opener("Locum AB", 4, 2).startswith(
        "Locum AB just put out a new tender, and you have bid on 4"
    )
    assert "usual work and region" in opener(None, 3, 1)
    assert "every few weeks" in opener(None, None, None)
