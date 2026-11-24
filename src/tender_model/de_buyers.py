"""German buyers: one definition of Deutsche Bahn, one buyer key, one check
that a modification and its original contract have the same buyer.

Deutsche Bahn group companies publish most German construction change
orders, so every table and expectation splits on is_deutsche_bahn; three
slightly different tests used to live in three scripts.
"""

from __future__ import annotations

import re

_STOP = {
    "land", "kreis", "stadt", "stadtverwaltung", "der", "die", "das", "den", "dem", "des",
    "und", "vertreten", "durch", "im", "am", "fuer", "für", "von", "beim", "zum", "zur",
    "bezeichnung", "derzeit",
}  # fmt: skip


def squash(s: str | None) -> str:
    s = re.sub(r"[.,\-–—/()\":;]", " ", (s or "").lower())
    return re.sub(r"\s+", " ", s).strip()


def is_deutsche_bahn(name: str | None) -> bool:
    """A Deutsche Bahn group buyer (DB Netz, DB InfraGO, DB Station&Service,
    its purchasing unit "Beschaffung Infrastruktur", ...)."""
    s = squash(name)
    return (
        s.startswith("db ")
        or "deutsche bahn" in s
        or "infrago" in s
        or "beschaffung infrastruktur" in s
    )


def buyer_group(name: str | None) -> str:
    return "deutsche_bahn" if is_deutsche_bahn(name) else "other"


def buyer_key(name: str | None) -> str:
    """One key per buyer across spellings: case, brackets (DB booking
    codes such as "(Bukr 16)"), "Bezeichnung:" artefacts and DB business-unit
    suffixes do not make a new buyer."""
    s = (name or "").lower()
    s = re.sub(r"^\s*bezeichnung:\s*", "", s)
    s = re.sub(r"\s*\(.*?\)\s*", " ", s)
    s = re.sub(r"\s*[–-]\s*geschäftsbereich.*$", "", s)
    return squash(s)


def _tokens(name: str | None) -> set[str]:
    return {t for t in squash(name).split() if t not in _STOP and len(t) > 1}


def buyer_grade(orig: str | None, mod: str | None) -> str:
    """How well the original contract's buyer matches the modification's.

    exact | prefix | tokens | alias | db_group | mismatch | missing.
    Everything but mismatch and missing counts as the same buyer.
    """
    a, b = squash(orig), squash(mod)
    if not a or not b:
        return "missing"
    if a == b:
        return "exact"
    if a.startswith(b[:40]) or b.startswith(a[:40]):
        return "prefix"
    ta, tb = _tokens(orig), _tokens(mod)
    if len(ta) >= 2 and ta <= tb or len(tb) >= 2 and tb <= ta:
        return "tokens"  # same authority, different word order or office
    la = re.search(r"landratsamt (\w+)", a) or re.search(r"landratsamt (\w+)", b)
    lb = re.search(r"landkreis (\w+)", b) or re.search(r"landkreis (\w+)", a)
    if la and lb and la.group(1) == lb.group(1) and la.group(1) not in _STOP:
        return "alias"  # district office vs district
    if is_deutsche_bahn(a) and is_deutsche_bahn(b):
        return "db_group"  # DB reorganisation (Netz -> InfraGO) and its buyers
    return "mismatch"


SAME_BUYER = {"exact", "prefix", "tokens", "alias", "db_group", "same_notice"}
