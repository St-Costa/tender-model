"""German company identity: no organisation number, so names carry it.

Normalise legal forms (GmbH, AG, GmbH & Co. KG, ...), transliterate umlauts
(Müller ~ Mueller), split "Niederlassung ..." branches off the head name,
and group by (head name, postcode). Consortia (ARGE, Bietergemeinschaft)
are kept as their own entity: decomposing members needs the notice text.
"""

from __future__ import annotations

import html
import re

_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})

# Trailing legal-form phrases, applied repeatedly ("gmbh & co kg",
# "gmbh und co kgaa", "ag", ...). Ampersands are kept until the end so the
# multi-token forms match. Each alternative carries its class so that
# distinct legal entities sharing a head (STRABAG AG vs STRABAG GmbH) do
# not merge.
_LEGAL_TAILS = [
    (re.compile(r"\s(gmbh\s*(und|&)\s*co\s*(kg|kgaa|ohg|mbh))\s*$"), "kg"),
    (re.compile(r"\s(co\s*kg|kg|kgaa|ohg)\s*$"), "kg"),
    (re.compile(r"\s(gmbh|ug|gbr|mbh)\s*$"), "gmbh"),
    (re.compile(r"\sag\s*$"), "ag"),
    (re.compile(r"\sse\s*$"), "se"),
    (re.compile(r"\s(ev|eg)\s*$"), "ev"),
    # Generic activity suffix, like Swedish "(publ)".
    (re.compile(r"\s(bauunternehmung|bauunternehmen)\s*$"), None),
]

_BRANCH = re.compile(r"\bniederlassung\b.*$", re.I)
_CONSORTIUM = re.compile(r"^(arge|bietergemeinschaft|arbeitsgemeinschaft)\b", re.I)


def _squash(s: str) -> str:
    s = html.unescape(s).lower()
    s = s.translate(_UMLAUTS)
    s = s.replace("&", " und ")
    s = re.sub(r"[.,()\-/;:\"]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def normalize_de_name(name: str) -> dict:
    """Split a German contractor name into head, branch and consortium flag."""
    s = html.unescape(name).lower().translate(_UMLAUTS)
    branch = None
    m = _BRANCH.search(s)
    if m:
        s, branch = s[: m.start()], m.group(0)
    s = re.sub(r"[.,()\-/;:\"]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    form_class: str | None = None
    prev = None
    while prev != s:
        prev = s
        for rx, cls in _LEGAL_TAILS:
            if rx.search(s):
                s = rx.sub("", s).strip()
                if cls is not None:
                    form_class = cls
    # A lone "&"/"co" left over from a legal form goes too.
    s = re.sub(r"\s(&|und co|co)\s*$", "", s).strip()
    head = re.sub(r"\s+", " ", s.replace("&", " und ")).strip()
    flat = _squash(name)
    return {
        "head": head,
        "form_class": form_class or "none",
        "branch": _squash(branch) if branch else None,
        "consortium": bool(_CONSORTIUM.match(flat)),
    }


def company_key(head: str, form_class: str | None = None) -> str:
    """Grouping key: normalised head plus legal-form class.

    The class keeps distinct entities apart (STRABAG AG vs STRABAG GmbH);
    postcodes are attributes, not key parts: same-head rows with different
    office postcodes are branches of one firm (e.g. Leonhard Weiss in
    73037/74589/76316).
    """
    return f"{head}|{form_class or 'none'}"


def group_contractors(records: list[dict]) -> dict[str, dict]:
    """Group contractor records {name, town, postal_code} into companies.

    Returns key -> {head, display, postal_code, towns, spellings, n}.
    Display is the most frequent published spelling.
    """
    groups: dict[str, dict] = {}
    for r in records:
        norm = normalize_de_name(r.get("name", ""))
        key = company_key(norm["head"], norm["form_class"])
        g = groups.setdefault(
            key,
            {
                "head": norm["head"],
                "postal_code": (r.get("postal_code") or "").strip(),
                "towns": set(),
                "spellings": {},
                "consortium": norm["consortium"],
                "n": 0,
            },
        )
        g["n"] += 1
        if r.get("town"):
            g["towns"].add(r["town"])
        if r.get("name"):
            g["spellings"][r["name"]] = g["spellings"].get(r["name"], 0) + 1
    for g in groups.values():
        g["display"] = max(g["spellings"], key=g["spellings"].get)
        g["towns"] = sorted(g["towns"])
    return groups
