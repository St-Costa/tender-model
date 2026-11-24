"""Euro amounts in German modification freetext (step 5 extension).

Buyers often state the change or the new total in words ("Der Wert dieser
Auftragsänderung beträgt 11.127,01 Euro netto", "Neuer Gesamtauftragswert
netto nach Nachtragsvereinbarung: 319.983,96 Euro") while the structured
value field carries a stale copy. This module extracts (amount, kind)
pairs: kind is change | new_total | before_total | None, decided by the
nearest preceding keyword within a window.
"""

from __future__ import annotations

import re

AMOUNT_RX = re.compile(
    r"(\d{1,3}(?:\.\d{3})+,\d{2}|\d+,\d{2}|\d{1,3}(?:\.\d{3})+|\d+)"
    r"\s*(?:€|Euro\b|EUR\b)"
)
WINDOW = 80

_CHANGE = [
    "auftragsänderung",
    "auftragsaenderung",
    "wert der änderung",
    "wert dieser änderung",
    "wert dieser auftragsänderung",
    "nachtragssumme",
    "nachtragsangebotssumme",
    "nachtrag beträgt",
    "nachtrag betraegt",
    "mehrkosten",
    "zusatzleistung beträgt",
]
_NEW = [
    "gesamtauftragswert nach",
    "gesamtauftragssumme nach",
    "neue auftragssumme",
    "neuer gesamtauftragswert",
    "neuer gesamt",
    "auftragswert nach",
    "auftragssumme nach",
]
_BEFORE = [
    "gesamtauftragswert vor",
    "gesamtauftragssumme vor",
    "bisheriger auftragswert",
    "bisherige auftragssumme",
    "ursprünglicher auftragswert",
    "auftragswert vor",
    "alte auftragssumme",
]


def parse_eur(raw: str) -> float:
    """German number to float: dots are thousands, comma is decimals."""
    s = raw.strip()
    if "," in s:
        return float(s.replace(".", "").replace(",", "."))
    return float(s.replace(".", ""))


def _kind_of(prefix: str) -> str | None:
    low = prefix.lower()
    for kw in _CHANGE:
        if kw in low:
            return "change"
    for kw in _NEW:
        if kw in low:
            return "new_total"
    for kw in _BEFORE:
        if kw in low:
            return "before_total"
    return None


def extract_amounts(text: str | None) -> list[dict]:
    """All Euro amounts with the kind of the nearest preceding keyword."""
    out = []
    for m in AMOUNT_RX.finditer(text or ""):
        start = max(0, m.start() - WINDOW)
        out.append(
            {
                "value": parse_eur(m.group(1)),
                "kind": _kind_of((text or "")[start : m.start()]),
                "context": ((text or "")[start : m.end()])[:120],
            }
        )
    return out


def text_growth(amounts: list[dict], orig_value: float | None) -> float | None:
    """Growth from text amounts: change/orig preferred; else (new-before)/before."""
    change = [a["value"] for a in amounts if a["kind"] == "change"]
    new = [a["value"] for a in amounts if a["kind"] == "new_total"]
    before = [a["value"] for a in amounts if a["kind"] == "before_total"]
    if change and orig_value and orig_value > 1.0:
        return change[0] / orig_value
    if new and before and before[0] > 1.0:
        return (new[0] - before[0]) / before[0]
    if new and orig_value and orig_value > 1.0:
        return (new[0] - orig_value) / orig_value
    return None
