"""Pre-eForms (TED R2.0.9) award notices: contractor, value, tenders.

German construction originals before late 2023 use the R2.0.9 forms
(F03 contract award, F06 utilities award, ...). The search API returns no
winner for them, so contractor identity comes from the XML:
FORM_SECTION/<Fxx_2014>/AWARD_CONTRACT/AWARDED_CONTRACT with
CONTRACTOR/ADDRESS_CONTRACTOR blocks, VAL_TOTAL values and
NB_TENDERS_RECEIVED counts.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

# FORM codes (without the _2014 suffix) that award a contract.
AWARD_FORMS = {"F03", "F06", "F12", "F15", "F20", "F21"}
# Forms that can never carry a contractor (notices, PINs, corrigenda).
NOTICE_FORMS = {"F01", "F02", "F04", "F05", "F07", "F08", "F14"}


def local(tag: str) -> str:
    return tag.split("}")[1] if "}" in tag else tag


def base_form(form: str | None) -> str | None:
    """F03_2014 -> F03."""
    if not form:
        return None
    return form.split("_")[0]


def kind_of(form: str | None) -> str:
    """award | notice | unknown."""
    b = base_form(form)
    if b in AWARD_FORMS:
        return "award"
    if b in NOTICE_FORMS:
        return "notice"
    return "unknown"


def parse_old_award(xml_bytes: bytes) -> dict:
    """Parse an R2.0.9 award/notice XML.

    Returns doc_id, version, form, kind, contractors, val_totals,
    proc_totals, n_tenders, n_awarded, n_unsuccessful, oj_refs.
    Unsuccessful lots (NO_AWARDED_CONTRACT) carry no contractor.
    """
    root = ET.fromstring(xml_bytes)
    form = category = form_lg = None
    for el in root.iter():
        if local(el.tag) == "FORM_SECTION":
            for c in list(el):
                form, category, form_lg = (
                    local(c.tag),
                    c.attrib.get("CATEGORY"),
                    c.attrib.get("LG"),
                )
                break
            break
    contractors: list[dict] = []
    for el in root.iter():
        if local(el.tag) != "CONTRACTOR":
            continue
        rec: dict = {}
        for x in el.iter():
            n = local(x.tag)
            if n in ("OFFICIALNAME", "ADDRESS", "TOWN", "POSTAL_CODE", "E_MAIL"):
                if (x.text or "").strip() and n not in rec:
                    rec[n.lower()] = (x.text or "").strip()
            elif n == "COUNTRY" and "country" not in rec:
                rec["country"] = x.attrib.get("VALUE", "")
        if rec.get("officialname"):
            contractors.append(rec)
    val_totals: list[tuple[str, float, str]] = []
    for el in root.iter():
        if local(el.tag) in ("VAL_TOTAL", "VAL_OBJECT"):
            try:
                val_totals.append(
                    (local(el.tag), float((el.text or "").strip()), el.attrib.get("CURRENCY", ""))
                )
            except ValueError:
                continue
    proc_totals: list[float] = []
    for el in root.iter():
        if local(el.tag) == "VALUE" and el.attrib.get("TYPE") == "PROCUREMENT_TOTAL":
            try:
                proc_totals.append(float((el.text or "").strip()))
            except ValueError:
                continue
    n_tenders: int | None = None
    for el in root.iter():
        if local(el.tag) == "NB_TENDERS_RECEIVED":
            try:
                n_tenders = int((el.text or "").strip())
                break
            except ValueError:
                continue
    n_awarded = n_unsuccessful = 0
    for el in root.iter():
        if local(el.tag) == "AWARDED_CONTRACT":
            n_awarded += 1
        elif local(el.tag) == "NO_AWARDED_CONTRACT":
            n_unsuccessful += 1
    contracting_buyer: str | None = None
    for el in root.iter():
        if local(el.tag) in ("ADDRESS_CONTRACTING_BODY", "ADDRESS_CONTRACTING_BODY_ADDITIONAL"):
            for x in el.iter():
                if local(x.tag) == "OFFICIALNAME" and (x.text or "").strip():
                    contracting_buyer = (x.text or "").strip()
                    break
            if contracting_buyer:
                break
    oj_refs = [
        (el.text or "").strip()
        for el in root.iter()
        if local(el.tag) == "NOTICE_NUMBER_OJ" and (el.text or "").strip()
    ]
    oj_self = [
        (el.text or "").strip()
        for el in root.iter()
        if local(el.tag) == "NO_DOC_OJS" and (el.text or "").strip()
    ]
    return {
        "doc_id": root.attrib.get("DOC_ID", ""),
        "version": root.attrib.get("VERSION", ""),
        "form": form,
        "form_lg": form_lg,
        "category": category,
        "kind": kind_of(form),
        "contractors": contractors,
        "val_totals": val_totals,
        "proc_totals": proc_totals,
        "n_tenders": n_tenders,
        "n_awarded": n_awarded,
        "n_unsuccessful": n_unsuccessful,
        "oj_refs": oj_refs,
        "oj_self": oj_self[:1],
        "contracting_buyer": contracting_buyer,
    }
