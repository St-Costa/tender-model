"""Cleaning and filters for TED notices.

Implements the "Usable tender" rule from docs/data/ted.md so every figure
downstream is computed on the same well-defined subset:

- single lot (multi-lot notices need per-lot XML, handled separately)
- not a framework agreement (several winners, ceiling as estimate)
- number of tenderer names matches the reported tender count within ±1
- exactly one winner, and the winner is among the tenderers
- at least 2 tenderers

Company identity: Swedish organisation number when present, otherwise a
normalised name. Firms of the same group stay separate (they compete
differently) and are grouped only in the account list.
"""

from __future__ import annotations

import html
import re

from .ted_api import vals

_AB_SUFFIX = re.compile(r"\b(ab|aktiebolag|publ)\b")
_APOSTROPHES = re.compile(r"[´'’`]")


def normalize_name(name: str) -> str:
    """Decode HTML entities, lower-case, strip Swedish company suffixes and
    apostrophes, collapse whitespace ("Byggmästar´n i Skåne AB" ->
    "byggmästarn i skåne")."""
    s = html.unescape(name).lower().replace("(publ)", " ")
    s = _APOSTROPHES.sub("", s)
    s = _AB_SUFFIX.sub(" ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip(" .,")


def normalize_org_id(value: str | None) -> str | None:
    """Strip whitespace from a published organisation identifier, or None."""
    if value is None:
        return None
    s = str(value).strip()
    return s or None


def canonical_org_id(value: str | None) -> str | None:
    """One spelling per Swedish organisation number: "NNNNNN-NNNN".

    Notices write the same number as "556613-4929", "5566134929" or as a VAT
    number "SE556613492901"; all become "556613-4929". Identifiers that are
    not Swedish organisation numbers are returned upper-cased and stripped,
    so they still group with themselves.
    """
    s = normalize_org_id(value)
    if s is None:
        return None
    digits = re.sub(r"\D", "", s)
    if len(digits) == 12 and digits.endswith("01") and s.upper().startswith("SE"):
        digits = digits[:10]
    if len(digits) == 10:
        return f"{digits[:6]}-{digits[6:]}"
    return re.sub(r"\s+", "", s).upper()


def notice_year(publication_number: str) -> str:
    """TED year of a notice or recovered lot ({pub}#{lot} -> year of pub)."""
    base = publication_number.split("#")[0]
    return base.rsplit("-", 1)[-1]


def tender_count(notice: dict) -> int | None:
    """Reported number of tenders received (BT-759/760), or None if missing."""
    codes = vals(notice, "received-submissions-type-code")
    raw = vals(notice, "received-submissions-type-val")
    for code, v in zip(codes, raw, strict=False):
        if code == "tenders":
            try:
                return int(float(v))
            except (TypeError, ValueError):
                return None
    return None


def tenderer_names(notice: dict) -> list[str]:
    """Sorted unique normalised tenderer names."""
    return sorted({normalize_name(x) for x in vals(notice, "organisation-name-tenderer") if x})


def winner_names(notice: dict) -> list[str]:
    return sorted({normalize_name(x) for x in vals(notice, "winner-name") if x})


def is_framework(notice: dict) -> bool:
    return any(x != "none" for x in vals(notice, "framework-agreement-lot"))


def is_single_lot(notice: dict) -> bool:
    return len(set(vals(notice, "result-lot-identifier"))) <= 1


def contract_value(notice: dict) -> float | None:
    """Winning value if published and positive, else estimate, else None.

    Placeholders (0, 0.01) are treated as missing: modification notices and
    some awards carry them (see docs/data/ted.md pitfalls).
    """
    for key in ("tender-value", "estimated-value-proc", "estimated-value-lot"):
        for raw in vals(notice, key):
            try:
                v = float(raw)
            except (TypeError, ValueError):
                continue
            if v > 1.0:
                return v
    return None


def estimated_value(notice: dict) -> float | None:
    """Estimated value published before bidding (lot, else procedure), or None."""
    for key in ("estimated-value-lot", "estimated-value-proc"):
        for raw in vals(notice, key):
            try:
                v = float(raw)
            except (TypeError, ValueError):
                continue
            if v > 1.0:
                return v
    return None


def tenderer_records(notice: dict) -> tuple[dict[str, str | None], dict[str, str]]:
    """Organisation number and published spelling per normalised tenderer name.

    The API returns names and identifiers as parallel arrays; when the
    identifier array is shorter, the missing tail is None.
    """
    names = [x for x in vals(notice, "organisation-name-tenderer") if x]
    ids = vals(notice, "organisation-identifier-tenderer")
    ids = ids + [None] * (len(names) - len(ids))
    orgs: dict[str, str | None] = {}
    raws: dict[str, str] = {}
    for name, org in zip(names, ids, strict=False):
        key = normalize_name(name)
        orgs.setdefault(key, org or None)
        raws.setdefault(key, name)
    return orgs, raws


def usable_reason(notice: dict) -> str | None:
    """None if the notice is a usable Swedish bid-win tender, else the reason."""
    if not is_single_lot(notice):
        return "multi-lot"
    if is_framework(notice):
        return "framework"
    tenderers = tenderer_names(notice)
    winners = winner_names(notice)
    if len(winners) != 1:
        return "winner-count"
    if winners[0] not in tenderers:
        return "winner-not-tenderer"
    if len(tenderers) < 2:
        return "single-tenderer"
    n = tender_count(notice)
    if n is None:
        return "missing-count"
    if abs(len(tenderers) - n) > 1:
        return "count-mismatch"
    return None


def is_usable(notice: dict) -> bool:
    return usable_reason(notice) is None


def parse_usable(notice: dict) -> dict:
    """Parse a usable notice into a tender record (raises ValueError if unusable)."""
    reason = usable_reason(notice)
    if reason is not None:
        raise ValueError(f"unusable tender: {reason}")
    tenderers = tenderer_names(notice)
    winner = winner_names(notice)[0]
    dates = vals(notice, "winner-decision-date")
    return {
        "publication_number": (vals(notice, "publication-number") or [None])[0],
        "tenderers": tenderers,
        "winner": winner,
        "n_bidders": len(tenderers),
        "value": contract_value(notice),
        "estimate": estimated_value(notice),
        "buyer": (vals(notice, "buyer-name") or [None])[0],
        "cpv": (vals(notice, "classification-cpv") or [None])[0],
        "criterion": (vals(notice, "award-criterion-type-lot") or [None])[0],
        "nuts": (vals(notice, "place-of-performance") or [None])[0],
        "decision_date": dates[0] if dates else None,
    }


def group_key(normalised_name: str) -> str:
    """Rough group key for the account list (e.g. 'peab sverige' -> 'peab').

    The model keeps legal entities separate; this is only used to roll them
    up when presenting accounts.
    """
    return normalised_name.split(" ")[0] if normalised_name else ""


def notice_of(publication_number: str) -> str:
    """Notice id of a tender record: "102849-2026#LOT-1" -> "102849-2026"."""
    return publication_number.split("#")[0]


def split_lot_values(records: list[dict], id_key: str = "id") -> list[dict]:
    """Share a multi-lot notice's value evenly among its lots, in place.

    Lots recovered from one notice all carry the notice-level value (the
    procedure estimate or total), so summing or taking medians over lots
    counts it once per lot. An even split is the only per-lot figure the API
    gives reliably (lot estimates are not aligned with lots).
    """
    from collections import Counter

    lots = Counter(notice_of(r[id_key]) for r in records)
    for r in records:
        k = lots[notice_of(r[id_key])]
        if k > 1 and r.get("value"):
            r["value"] = r["value"] / k
    return records
