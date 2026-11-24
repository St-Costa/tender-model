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
    (re.compile(r"\s(ag|aktiengesellschaft)\s*$"), "ag"),
    (re.compile(r"\sse\s*$"), "se"),
    (re.compile(r"\s(ev|eg)\s*$"), "ev"),
    # Generic activity suffix, like Swedish "(publ)".
    (re.compile(r"\s(bauunternehmung|bauunternehmen)\s*$"), None),
]

# Branch markers: "Niederlassung", "Zweigniederlassung", and the "NL"
# abbreviation right after a legal form ("Sauter Cumulus GmbH NL Nord").
_BRANCH = re.compile(
    r"\b(zweig)?niederlassung\b.*$|(?:(?<=gmbh)|(?<=mbh)|(?<=\sag))\s+nl\b.*$", re.I
)
# The firm ends at its first legal form: what follows is a branch, an
# address, a town or a description ("Ed. Züblin AG, Albstadtweg 3",
# "Siemens AG / Smart Infrastructure", "THG Baugesellschaft mbH - Tief-…").
# Not when the rest names another firm ("Köhler … KG - C. Schnorpfeil … KG").
_FORM = r"(?:gmbh\s*(?:&|und)\s*co\.?\s*(?:kgaa|kg|ohg)|gmbh|mbh|kgaa|kg|ag|se|aktiengesellschaft)"
_AFTER_FORM = re.compile(rf"^(.*?\b{_FORM})(?![\w&])(.+)$")
_ANY_FORM = re.compile(rf"\b{_FORM}\b")
# "BIEGE" is the usual abbreviation of Bietergemeinschaft.
_CONSORTIUM = re.compile(r"^(arge|biege|bietergemeinschaft|arbeitsgemeinschaft)\b", re.I)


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
    m = _AFTER_FORM.match(s)
    if m and not _ANY_FORM.search(m.group(2)):
        s = m.group(1)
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


_REFERENCE = re.compile(r"^\s*(siehe|see|vgl\.?|wie unter|s\.\s)", re.I)
_LEGAL_ANYWHERE = re.compile(r"\b(gmbh|mbh|ag|se|kg|kgaa|ohg|gbr|ug|e\.?\s?k\.?)\b", re.I)


def is_placeholder_name(name: str | None) -> bool:
    """A contractor field that names no firm: a cross-reference ("siehe
    Punkt V.2.3") or a contract number or title typed in the name field
    ("19FEI40737 – S21; PFA 1.4 – Brücken …"). A firm name may start with a
    digit ("30°-SOLAR GmbH") but then carries a legal form."""
    if not name or not name.strip():
        return True
    if _REFERENCE.match(name):
        return True
    return name.strip()[0].isdigit() and not _LEGAL_ANYWHERE.search(name)


def merge_unclassed(keys) -> dict[str, str]:
    """Map "head|none" onto the head's single classed key, when there is one.

    A spelling without the legal form ("Hentschke Bau") is the same firm as
    the only classed spelling of that head ("Hentschke Bau GmbH"). With two
    or more classes (STRABAG AG and STRABAG GmbH) the unclassed spelling is
    ambiguous and stays apart.
    """
    classes: dict[str, set[str]] = {}
    for k in keys:
        head, cls = k.rsplit("|", 1)
        classes.setdefault(head, set()).add(cls)
    out = {}
    for head, cls in classes.items():
        named = cls - {"none"}
        if "none" in cls and len(named) == 1:
            out[f"{head}|none"] = f"{head}|{next(iter(named))}"
    return out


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
