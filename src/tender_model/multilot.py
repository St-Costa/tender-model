"""Multi-lot recovery from eForms XML (Day-1 extension, +445 notices).

Chain: full LotTender -> TenderLot (lot id) + Tenderer (ORG-xxxx) ->
Organizations table -> (company name, CompanyID org-number). Winner per
lot is assigned ONLY by unambiguous normalized-name match against the
API winner-name array; ambiguous lots are dropped and counted, never
guessed. Lots passing the usable filter enter the DB as {pub}#{lot}.
"""

from __future__ import annotations

import re
import urllib.request
import xml.etree.ElementTree as ET


def local(tag: str) -> str:
    return tag.split("}")[1] if "}" in tag else tag


def fetch_xml(publication_number: str, timeout: int = 60) -> bytes:
    url = f"https://ted.europa.eu/en/notice/{publication_number}/xml"
    req = urllib.request.Request(url, headers={"User-Agent": "tender-model/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_lots(xml_bytes: bytes) -> tuple[dict[str, dict], list[dict]]:
    """Returns (org_table, tenders). org_table: ORG-id -> {name, company_id}.

    tenders: [{tender_id, lot_id, org_id, title}]. Bidder chain: full
    LotTender -> TenderingParty TPA-ref -> top-level TenderingParty(TPA)
    -> Tenderer ORG-ref -> Organizations table.
    """
    root = ET.fromstring(xml_bytes)
    orgs: dict[str, dict] = {}
    for el in root.iter():
        if local(el.tag) != "Organization":
            continue
        oid, name, cid = None, None, None
        for x in el.iter():
            n = local(x.tag)
            if n == "ID" and (x.text or "").startswith("ORG-") and oid is None:
                oid = (x.text or "").strip()
            elif n == "Name" and name is None and (x.text or "").strip():
                name = (x.text or "").strip()
            elif n == "CompanyID" and cid is None and (x.text or "").strip():
                cid = (x.text or "").strip()
        if oid:
            orgs[oid] = {"name": name, "company_id": cid}
    # Top-level TPA -> ORG map (direct children TenderingParty with Tenderer).
    parent = {c: p for p in root.iter() for c in p}
    tpa_to_org: dict[str, str] = {}
    for el in root.iter():
        if local(el.tag) != "TenderingParty":
            continue
        tpa, org = None, None
        for c in list(el):
            n = local(c.tag)
            if n == "ID" and (c.text or "").startswith("TPA-"):
                tpa = (c.text or "").strip()
            elif n == "Tenderer":
                for cc in cc_iter(c):
                    if local(cc.tag) == "ID" and (cc.text or "").startswith("ORG-"):
                        org = (cc.text or "").strip()
        # Only top-level mappings (parent is NoticeResult-like, not LotTender).
        if tpa and org and local(parent.get(el).tag) != "LotTender":
            tpa_to_org[tpa] = org
    tenders = []
    for lt in root.iter():
        if local(lt.tag) != "LotTender":
            continue
        d: dict = {"tender_id": None, "lot_id": None, "org_id": None, "title": None}
        has_party = False
        for c in lt:
            n = local(c.tag)
            if n == "ID" and d["tender_id"] is None:
                d["tender_id"] = (c.text or "").strip()
            elif n == "TenderingParty":
                has_party = True
                for cc in cc_iter(c):
                    if local(cc.tag) == "ID" and (cc.text or "").startswith("TPA-"):
                        d["org_id"] = tpa_to_org.get((cc.text or "").strip())
            elif n == "TenderLot":
                for cc in c:
                    if local(cc.tag) == "ID":
                        d["lot_id"] = re.sub(r"^LOT-0*", "LOT-", (cc.text or "").strip())
            elif n == "TenderReference":
                for cc in c:
                    if local(cc.tag) == "ID":
                        d["title"] = (cc.text or "").strip()[:80]
        if d["tender_id"] and has_party:
            tenders.append(d)
    return orgs, tenders


def norm_org(value: str | None) -> str | None:
    """Normalize an organisation number to bare digits (556xxx-xxxx -> 556xxxxxxxxx)."""
    if value is None:
        return None
    digits = re.sub(r"\D", "", str(value))
    return digits or None


def cc_iter(el):
    yield from list(el)
    for c in list(el):
        yield from cc_iter(c)
