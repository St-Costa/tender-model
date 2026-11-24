"""Lead-list rules."""

from tender_model.calls import win_rates


def bands(w23, b23, w45, b45, w69, b69, w10, b10):
    return {
        "2-3": {"wins": w23, "bids": b23},
        "4-5": {"wins": w45, "bids": b45},
        "6-9": {"wins": w69, "bids": b69},
        "10+": {"wins": w10, "bids": b10},
    }


def test_win_rates():
    r = win_rates(bands(4, 10, 2, 15, 0, 15, 0, 6))
    assert r["few"] == {"wins": 6, "bids": 25, "rate": 0.24}
    assert r["crowded"] == {"wins": 0, "bids": 21, "rate": 0.0}
    assert win_rates(bands(0, 0, 0, 0, 1, 5, 0, 0))["few"]["rate"] is None


def test_pitch_of():
    from tender_model.calls import pitch_of

    assert pitch_of(0.87, 0.75, 0.0, 0.13, 21) == "waste"
    assert pitch_of(0.69, 0.75, 0.17, 0.13, 12) == "capacity"
    assert pitch_of(0.70, 0.75, 0.05, 0.13, 20) == "waste"  # fine overall, poor when crowded
    assert pitch_of(0.70, 0.75, 0.0, 0.13, 3) == "capacity"  # too few crowded bids to say


def test_class_of():
    from tender_model.calls import class_of

    assert class_of(0.3, "waste", crowded=True) == "hot"
    assert class_of(0.3, "waste", crowded=False) == "warm"
    assert class_of(0.3, "capacity", crowded=False) == "hot"
    assert class_of(0.15, "capacity", crowded=True) == "warm"
    assert class_of(0.05, "waste", crowded=True) == "cold"
    assert class_of(None, "waste", None) == "cold"


def test_tone_vs_avg():
    from tender_model.calls import tone_vs_avg

    assert tone_vs_avg(16, 5.2, higher_is_good=True, relative=True) == "good"
    assert tone_vs_avg(5.4, 5.2, higher_is_good=True, relative=True) == ""
    assert tone_vs_avg(0.87, 0.75, higher_is_good=False, relative=False) == "bad"
    assert tone_vs_avg(0.69, 0.75, higher_is_good=False, relative=False) == "good"
    assert tone_vs_avg(0.31, 0.30, higher_is_good=True, relative=False) == ""


def test_times_avg():
    from tender_model.calls import times_avg

    assert times_avg(16, 5.2) == "3×"
    assert times_avg(7.5, 5.2) == "1.4×"
    assert times_avg(3, 5.2) == "0.6×"
    assert times_avg(5.4, 5.2) == "~"
