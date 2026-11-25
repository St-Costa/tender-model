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

# FORM codes (without the _2014 suffix) of contract award notices. F20 is a
# modification of an awarded contract, F15 a voluntary ex-ante transparency
# notice (an intention to award, often followed by an F03): neither is an
# award, and counting them as awards inflated the 2022-2023 denominator by
# 20,199 modification notices.
AWARD_FORMS = {"F03", "F06"}
MODIFICATION_FORMS = {"F20"}
# Forms that are not awards (notices, PINs, corrigenda, VEAT, contests).
NOTICE_FORMS = {"F01", "F02", "F04", "F05", "F07", "F08", "F12", "F14", "F15", "F21"}


def local(tag: str) -> str:
    return tag.split("}")[1] if "}" in tag else tag


def base_form(form: str | None) -> str | None:
    """F03_2014 -> F03."""
    if not form:
        return None
    return form.split("_")[0]


def kind_of(form: str | None) -> str:
    """award | modification | notice | unknown."""
    b = base_form(form)
    if b in AWARD_FORMS:
        return "award"
    if b in MODIFICATION_FORMS:
        return "modification"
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


def oj_to_pub(oj: str | None) -> str | None:
    """ "2019/S 076-181842" -> "181842-2019" (the OJ number ends with the
    publication number)."""
    if not oj:
        return None
    parts = oj.replace(" ", "").split("/")
    if len(parts) != 2 or "-" not in parts[1] or not parts[0].isdigit():
        return None
    num = parts[1].rsplit("-", 1)[1]
    return f"{int(num):06d}-{parts[0]}" if num.isdigit() else None


def _text(el) -> str:
    return " ".join(t.strip() for t in el.itertext() if t.strip())


def _names(block) -> list[str]:
    return [
        (x.text or "").strip()
        for x in block.iter()
        if local(x.tag) == "OFFICIALNAME" and (x.text or "").strip()
    ]


def parse_f20(xml_bytes: bytes) -> dict:
    """An R2.0.9 contract modification (F20): what changed, on which contract.

    Returns pub, link (publication number of the modified contract's
    notice), buyer, cause, contractors (of the modified contract), the total
    value before and after this modification, and the description text.
    """
    root = ET.fromstring(xml_bytes)
    pub = link = buyer = None
    cause = "unknown"
    contractors: list[str] = []
    award_contractors: list[str] = []
    before = after = None
    texts: list[str] = []
    for el in root.iter():
        n = local(el.tag)
        if n == "NOTICE_DATA" and pub is None:
            for x in el:
                if local(x.tag) == "NO_DOC_OJS":
                    pub = oj_to_pub((x.text or "").strip())
                elif local(x.tag) == "REF_NOTICE" and link is None:
                    link = oj_to_pub(_text(x))
        elif n == "NOTICE_NUMBER_OJ" and link is None:
            link = oj_to_pub((el.text or "").strip())
        elif n == "ADDRESS_CONTRACTING_BODY" and buyer is None:
            names = _names(el)
            buyer = names[0] if names else None
        elif n == "DESCRIPTION_PROCUREMENT":
            contractors = _names(el)
            texts += [_text(x) for x in el if local(x.tag) == "SHORT_DESCR"]
        elif n == "AWARD_CONTRACT" and not award_contractors:
            award_contractors = _names(el)
        elif n in ("ADDITIONAL_NEED", "ADDITIONNAL_NEED"):  # both spellings occur
            cause = "additional_works"
            texts.append(_text(el))
        elif n == "UNFORESEEN_CIRCUMSTANCE":
            cause = "unforeseen"
            texts.append(_text(el))
        elif n == "INFO_MODIFICATIONS":
            texts += [_text(x) for x in el if local(x.tag) == "SHORT_DESCR"]
        elif n in ("VAL_TOTAL_BEFORE", "VAL_TOTAL_AFTER"):
            try:
                v = float((el.text or "").strip())
            except ValueError:
                continue
            if n == "VAL_TOTAL_BEFORE":
                before = v
            else:
                after = v
    return {
        "pub": pub,
        "link": link,
        "buyer": buyer,
        "cause": cause,
        "contractors": contractors or award_contractors,
        "value_before": before,
        "value_after": after,
        "text": " ".join(t for t in texts if t),
    }


def follow_old(
    pub: str, parsed: dict[str, dict], oj_to_award: dict[str, list[str]], max_hops: int = 10
) -> tuple[str | None, str]:
    """From an old-form notice to the award of the contract, never guessing.

    award -> itself; modification (F20) -> the notice it refers to;
    contract notice -> the single cached award that cites its OJ number.
    Keys of parsed and the returned publication numbers are unpadded.
    Returns (award or None, route or reason).
    """
    route = "direct"
    seen: set[str] = set()
    for _ in range(max_hops):
        if pub in seen:
            return None, "link_cycle"
        seen.add(pub)
        r = parsed.get(pub)
        if r is None:
            return None, "not_fetched"
        if r.get("error"):
            return None, "xml_error"
        kind = r.get("kind")
        if kind == "award":
            return pub, route
        if kind == "modification":
            refs = {oj_to_pub(o) for o in r.get("oj_refs", [])} - {None}
            if len(refs) != 1:
                return None, "modification_link_unclear"
            num, year = next(iter(refs)).split("-")
            pub, route = f"{int(num)}-{year}", "via_modification"
            continue
        if kind == "notice":
            cands = {c for oj in r.get("oj_self", []) for c in oj_to_award.get(oj, [])}
            if len(cands) == 1:
                return next(iter(cands)), "via_notice"
            return None, "several_awards_for_notice" if cands else "no_award_for_notice"
        return None, f"other_form:{r.get('form')}"
    return None, "chain_too_long"
