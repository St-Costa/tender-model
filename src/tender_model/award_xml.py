"""Award XML parsing (eForms): per-lot criteria + strategic flags.

UBC-flavored notices carry AwardingCriterionTypeCode (price/quality/cost)
per lot and ProcurementAdditionalType strategic-procurement codes
(env-imp, soc-obj, ...). Numeric weights are usually absent (only in
attached documents), so weights are NOT parsed — the presence/type of
criteria and green/social flags is the usable signal.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path


def local(tag: str) -> str:
    return tag.split("}")[1] if "}" in tag else tag


def parse_award(xml_bytes: bytes) -> dict:
    """Returns {lots: {lot_id: [criterion types]}, env, soc, eu_funded}."""
    root = ET.fromstring(xml_bytes)
    lots: dict[str, list[str]] = {}
    env = soc = False
    eu_funded: str | None = None
    for el in root.iter():
        n = local(el.tag)
        if n == "ProcurementProjectLot":
            lot_id = None
            crits: list[str] = []
            for c in el.iter():
                cn = local(c.tag)
                if cn == "ID" and c.get("schemeName") == "Lot" and lot_id is None:
                    lot_id = (c.text or "").strip()
                elif cn == "AwardingCriterionTypeCode" and (c.text or "").strip():
                    crits.append((c.text or "").strip())
            if lot_id:
                lots.setdefault(re_sub_lot(lot_id), []).extend(crits)
        elif n == "ProcurementTypeCode" and c_listname(el) == "strategic-procurement":
            code = (el.text or "").strip()
            if code.startswith("env"):
                env = True
            elif code.startswith("soc"):
                soc = True
        elif n == "FundingProgramCode" and eu_funded is None:
            eu_funded = (el.text or "").strip()
    return {"lots": lots, "env": env, "soc": soc, "eu_funded": eu_funded}


def publication_date(xml_bytes: bytes) -> str | None:
    """Day the notice was published on TED (YYYY-MM-DD): when a win becomes
    public. The award decision can be weeks earlier."""
    for el in ET.fromstring(xml_bytes).iter():
        if local(el.tag) == "PublicationDate" and (el.text or "").strip():
            return el.text.strip()[:10]
    return None


def re_sub_lot(lot_id: str) -> str:
    return re.sub(r"^LOT-0*", "LOT-", lot_id)


def c_listname(el) -> str:
    return el.get("listName") or ""


def load_flags(raw_dir: str | Path = "data/raw") -> dict:
    """Load cached award flags {pub: {lots, env, soc}}; {} if not parsed yet."""
    import json

    p = Path(raw_dir) / "award_flags.json"
    if p.exists():
        return json.loads(p.read_text())
    return {}


def lot_criterion(flags: dict, pub: str, fallback: str | None) -> str | None:
    """Per-lot criterion from XML when available (lots share notice-level otherwise)."""
    base, _, lot = pub.partition("#")
    entry = flags.get(base)
    if entry and lot:
        for lot_id, crits in (entry.get("lots") or {}).items():
            if lot_id == lot or lot_id == re_sub_lot(lot):
                if any(c == "quality" for c in crits):
                    return "quality"
                if any(c == "cost" for c in crits):
                    return "cost"
                if crits:
                    return "price"
    return fallback
