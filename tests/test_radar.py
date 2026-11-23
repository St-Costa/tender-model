"""Tests for the variant-radar taxonomy (no network)."""

from tender_model.radar import cause_of, mod_value, prev_links, subtags


def test_cause_mapping():
    assert cause_of(["add-wss"]) == ("additional_works", False)
    assert cause_of(["mod-cir"]) == ("unforeseen", False)
    assert cause_of(["mod-repl", "add-wss"])[1] is True
    assert cause_of(["???"]) == ("unknown", False)


def test_value_placeholders():
    assert mod_value("0.01") is None
    assert mod_value("0") is None
    assert mod_value("551475.17") == 551475.17
    assert mod_value(None) is None


def test_prev_links_normalizes_shapes():
    assert prev_links(["a", "b"]) == ["a", "b"]
    assert prev_links({"deu": ["a"]}) == ["a"]
    assert prev_links(None) == []


def test_german_subtags():
    assert "time" in subtags("Bauzeitverlängerung um 3 Monate")
    assert "cost" in subtags("Nachtrag Mehrkosten 50 TEUR")
    assert subtags("routine Abnahme ohne Folgen") == []
