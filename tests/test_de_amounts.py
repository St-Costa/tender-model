"""Tests for German freetext amount extraction (synthetic, no network)."""

from tender_model.de_amounts import extract_amounts, parse_eur, text_growth


def test_parse_german_numbers():
    assert parse_eur("11.127,01") == 11127.01
    assert parse_eur("21.640,40") == 21640.40
    assert parse_eur("10.000") == 10000.0
    assert parse_eur("270,00") == 270.0


def test_change_keyword():
    text = "Der Wert dieser Auftragsänderung beträgt 11.127,01 Euro netto."
    out = extract_amounts(text)
    assert len(out) == 1 and out[0]["kind"] == "change" and out[0]["value"] == 11127.01


def test_new_and_before_totals():
    text = (
        "Der Gesamtauftragswert vor dieser Änderung beträgt 6.676.729,71 Euro netto. "
        "Der Gesamtauftragswert nach dieser Änderung beträgt 6.687.856,71 Euro netto."
    )
    kinds = {a["kind"]: a["value"] for a in extract_amounts(text)}
    assert kinds == {"before_total": 6676729.71, "new_total": 6687856.71}
    assert abs(text_growth(extract_amounts(text), None) - 0.00167) < 1e-4


def test_new_total_alone_with_orig():
    text = "Neuer Gesamtauftragswert Netto nach Nachtragsvereinbarung: 319.983,96 Euro"
    assert abs(text_growth(extract_amounts(text), 290440.41) - 0.1017) < 1e-3


def test_unclassified_amounts_give_no_growth():
    text = "Mehraufwand ca. (270,00m²) 10.000€; Mauerwerk ca. (1,0psch) 4.000,00€"
    out = extract_amounts(text)
    assert [a["value"] for a in out] == [10000.0, 4000.0]
    assert all(a["kind"] is None for a in out)
    assert text_growth(out, 1502996.8) is None


def test_change_preferred_over_totals():
    text = (
        "Der Wert dieser Auftragsänderung beträgt 13.180,20 Euro netto. "
        "Der Gesamtauftragswert vor dieser Änderung beträgt 5.825.390,76 Euro."
    )
    assert abs(text_growth(extract_amounts(text), 4940715.0) - 13180.2 / 4940715.0) < 1e-9
