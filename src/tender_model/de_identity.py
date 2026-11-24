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
# multi-token forms match.
_LEGAL_TAIL = re.compile(
    r"\s(gmbh(\s*(und|&)\s*co\s*(kg|kgaa|ohg|mbh)?)?"
    r"|co\s*kg|ag|se|ug|gbr|kgaa|ohg|ev|eg|mbh)\s*$"
)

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
    prev = None
    while prev != s:
        prev = s
        s = _LEGAL_TAIL.sub("", s).strip()
    # A lone "&"/"co" left over from a legal form goes too.
    s = re.sub(r"\s(&|und co|co)\s*$", "", s).strip()
    head = re.sub(r"\s+", " ", s.replace("&", " und ")).strip()
    flat = _squash(name)
    return {
        "head": head,
        "branch": _squash(branch) if branch else None,
        "consortium": bool(_CONSORTIUM.match(flat)),
    }


def company_key(head: str, postal_code: str | None) -> str:
    """Grouping key: normalised head name plus postcode."""
    return f"{head}|{(postal_code or '').strip()}"


def group_contractors(records: list[dict]) -> dict[str, dict]:
    """Group contractor records {name, town, postal_code} into companies.

    Returns key -> {head, display, postal_code, towns, spellings, n}.
    Display is the most frequent published spelling.
    """
    groups: dict[str, dict] = {}
    for r in records:
        norm = normalize_de_name(r.get("name", ""))
        key = company_key(norm["head"], r.get("postal_code"))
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
