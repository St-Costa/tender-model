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
