"""Lead-list rules."""

from tender_model.calls import angle, lead_class, match_reason, rate_tone, win_rates


def bands(w23, b23, w45, b45, w69, b69, w10, b10):
    return {
        "2-3": {"wins": w23, "bids": b23},
        "4-5": {"wins": w45, "bids": b45},
        "6-9": {"wins": w69, "bids": b69},
        "10+": {"wins": w10, "bids": b10},
    }


def test_match_reason_prefers_buyer():
    assert match_reason(4, 9) == (2, 4)
    assert match_reason(1, 3) == (1, 3)
    assert match_reason(1, 2) is None


def test_lead_class():
    assert [lead_class(2), lead_class(1), lead_class(None)] == ["hot", "warm", "cold"]


def test_win_rates():
    r = win_rates(bands(4, 10, 2, 15, 0, 15, 0, 6))
    assert r["few"] == {"wins": 6, "bids": 25, "rate": 0.24}
    assert r["crowded"] == {"wins": 0, "bids": 21, "rate": 0.0}
    assert win_rates(bands(0, 0, 0, 0, 1, 5, 0, 0))["few"]["rate"] is None


def test_angle():
    assert (
        angle(6.7, 0.18)
        == "Go/no-go check before pricing: a crowded tender (they win 18% of those)."
    )
    assert angle(2.0, 0.18).startswith("A tender worth winning")
    assert angle(None, None).startswith("Fewer wasted bids")


def test_rate_tone():
    assert rate_tone(0.86, "loss") == "bad"
    assert rate_tone(0.70, "loss") == ""
    assert rate_tone(0.10, "crowded") == "bad"
    assert rate_tone(0.18, "crowded") == ""
    assert rate_tone(0.18, "crowded", compare=0.37) == "bad"
    assert rate_tone(0.37, "few") == "good"
    assert rate_tone(None, "few") == ""


def test_class_of():
    from tender_model.calls import class_of

    assert [class_of(0.3), class_of(0.15), class_of(0.05), class_of(None)] == [
        "hot",
        "warm",
        "cold",
        "cold",
    ]


def test_vs_avg():
    from tender_model.calls import vs_avg

    assert vs_avg(26, 22.4, relative=True) == ("+16%", "+")
    assert vs_avg(23, 22.4, relative=True) == ("~", "~")
    assert vs_avg(0.70, 0.76, relative=False) == ("-6 pts", "-")
    assert vs_avg(0.18, 0.17, relative=False) == ("~", "~")
