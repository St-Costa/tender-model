"""Variant radar (Germany, demo): contract modifications taxonomy + linking.

Cause taxonomy is the buyer's own justification code (authoritative, no LLM
needed for the top level). A keyword v0 tags German free text with sub-causes
(time / cost / defect / design); the planned LLM classifier would refine
these tags — the hand-check sample in the report is the hook for it.

Linking: modification -> original award via
modification-previous-notice-identifier. Most 2025 modifications point at
pre-2025 awards outside the downloaded corpus, so the link rate is
reported, not hidden; contractor names exist only for linked rows.
"""

from __future__ import annotations

import re

# Buyer-declared justification codes (eForms BT): code -> (label, explanation).
CAUSES = {
    "add-wss": ("additional_works", "additional works/services by the same contractor"),
    "mod-cir": ("unforeseen", "need from circumstances a diligent authority could not foresee"),
    "mod-nons": ("non_substantial", "non-substantial modification"),
    "mod-repl": ("replacement", "replacement of the contractor"),
    "mod-minv": ("de_minimis", "modification below the thresholds"),
    "mod-rev": ("review_clause", "modification provided for in a review clause"),
}

SUBTAGS = {
    "time": re.compile(r"bauzeit|frist|verzöger|termin", re.I),
    "cost": re.compile(r"mehrkosten|nachtrag|mehrvergüt|zusatzvergüt", re.I),
    "defect": re.compile(r"mangel|mängel|gewährleist|schaden", re.I),
    "design": re.compile(r"planung|planänderung|umplanung|ausführungsänderung", re.I),
}


def cause_of(justifications: list[str]) -> tuple[str, bool]:
    """Map justification codes to the primary cause; True if multi-coded."""
    for j in justifications:
        if j in CAUSES:
            return CAUSES[j][0], len(justifications) > 1
    return "unknown", len(justifications) > 1


def subtags(text: str) -> list[str]:
    return sorted(tag for tag, rx in SUBTAGS.items() if rx.search(text or ""))


def mod_value(raw) -> float | None:
    """Modification value; placeholders (<= 1.0) and garbage are None."""
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return None
    return v if v > 1.0 else None


def prev_links(value) -> list[str]:
    """Normalize the previous-notice identifier field to a list of ids."""
    if value is None:
        return []
    if isinstance(value, dict):
        out: list[str] = []
        for v in value.values():
            out.extend(v if isinstance(v, list) else [v])
        return [str(x) for x in out if x]
    if isinstance(value, list):
        return [str(x) for x in value if x]
    return [str(value)]
