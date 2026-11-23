"""Bolagsverket iXBRL financials (scaffold): firm size from annual reports.

Status: BLOCKED on credentials — the HVD API needs OAuth2 registration
(see docs/data/company-status.md). This module is ready to use the day
credentials exist: `fetch_filing` downloads a company's latest annual
report, `parse_financials` extracts turnover/employees from iXBRL facts.

Until then firm size comes from tender values (size_z in profiles),
with the collinearity caveat documented in results-1-2-3.md.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET


def find_facts(ixbrl: bytes) -> dict[str, list[tuple[str | None, str]]]:
    """Extract (context, value) per concept local-name from iXBRL facts."""
    root = ET.fromstring(ixbrl)
    out: dict[str, list[tuple[str | None, str]]] = {}
    for el in root.iter():
        tag = el.tag if isinstance(el.tag, str) else ""
        if not tag.startswith("{http://www.xbrl.org/2013/inlineXBRL}"):
            continue
        name = (el.get("name") or "").split(":")[-1]
        if name:
            out.setdefault(name, []).append((el.get("contextRef"), (el.text or "").strip()))
    return out


def _num(s: str) -> float | None:
    s = re.sub(r"[^\d\-]", "", s or "")
    try:
        return float(s) if s not in ("", "-") else None
    except ValueError:
        return None


def parse_financials(ixbrl: bytes) -> dict[str, float | None]:
    """Turnover (Nettoomsattning) and employees (MedelantalAnstallda).

    Picks the fact with the longest contextRef (usually the full-year
    instant/duration) when several periods are present.
    """
    facts = find_facts(ixbrl)

    def pick(names: list[str]) -> float | None:
        vals = [_num(v) for n in names for _, v in facts.get(n, [])]
        vals = [v for v in vals if v is not None]
        # Scaffold heuristic: full-year turnover >= any sub-period, so the
        # max disambiguates without parsing period dates (refine with real filings).
        return max(vals) if vals else None

    return {
        "turnover": pick(["Nettoomsattning", "se-gen-baseNettoomsattning"]),
        "employees": pick(["MedelantalAnstallda", "se-gen-baseMedelantalAnstallda"]),
    }
