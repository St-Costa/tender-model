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
        "Lost all 21 bids against 6+ competitors, vs 24% with fewer"
    )
    assert why_text(bands(10, 30, 7, 16, 4, 20, 1, 8)) == (
        "Won 18% of 28 bids against 6+ competitors, vs 37% with fewer"
    )
    assert why_text(bands(1, 2, 0, 1, 1, 10, 0, 5)) == "Won 7% of 15 bids against 6+ competitors"


def test_story_holds():
    from tender_model.calls import story_holds

    assert story_holds(bands(4, 10, 2, 15, 0, 15, 0, 6))  # 24% with fewer, 0% with 6+
    assert not story_holds(bands(1, 10, 2, 9, 3, 7, 1, 3))  # 16% with fewer, 40% with 6+
    assert not story_holds(bands(1, 2, 0, 1, 6, 10, 0, 4))  # 43% with 6+, little else
    assert story_holds(bands(1, 2, 0, 1, 1, 10, 0, 3))  # 8% with 6+, below 1 in 6
