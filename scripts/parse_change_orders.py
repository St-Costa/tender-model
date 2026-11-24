"""Steps 4-6: parse the originals, validate links, group companies.

Reads data/raw/change_orders_links.json + data/raw/xml_de/ +
data/raw/deu_orig_eforms.json + data/raw/DEU-awards-2025.json.
Writes data/raw/change_orders_parsed.json: one row per (modification, link).

Attribution rules (see docs/change-orders/step0-spike.md):
- pre-eForms award with exactly one contractor -> that contractor;
  several contractors or several distinct values -> ambiguous (contract
  counts kept, contractor ranking excluded).
- original value: PROCUREMENT_TOTAL, else the single distinct VAL_TOTAL.
- eForms originals (2024+, and late-2023 notices whose XML is eForms):
  followed to the award (tender_model.eforms_original), then winner-name,
  tender-value, tenders received. A contract notice with several awards in
  its procedure, or a modification chain that forks, stays unattributed.
- notice-kind links (F02/F05/F14/...): followed to the award via the
  OJ reference map; no award found -> unattributed, never guessed.
- buyer match graded exact/prefix/mismatch on normalised names.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from tender_model import ted_api as api
from tender_model.change_value import classify_mod_value, contract_growth, row_growth
from tender_model.de_amounts import extract_amounts, text_growth
from tender_model.de_identity import company_key, normalize_de_name
from tender_model.eforms_original import is_eforms_xml, notice_type, resolve_award
from tender_model.old_award import parse_old_award
from tender_model.radar import cause_of, mod_value

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = RAW / "change_orders_parsed.json"


def squash(s: str | None) -> str:
    s = re.sub(r"[.,\-–—/()\":;]", " ", (s or "").lower())
    return re.sub(r"\s+", " ", s).strip()


def is_db_group(name: str | None) -> bool:
    s = squash(name)
    return (
        s.startswith("db ")
        or "deutsche bahn" in s
        or "infrago" in s
        or "beschaffung infrastruktur" in s
    )


_STOP = {
    "land",
    "kreis",
    "stadt",
    "stadtverwaltung",
    "der",
    "die",
    "das",
    "den",
    "dem",
    "des",
    "und",
    "vertreten",
    "durch",
    "im",
    "am",
    "fuer",
    "für",
    "von",
    "beim",
    "zum",
    "zur",
    "bezeichnung",
    "derzeit",
}


def _tokens(name: str | None) -> set[str]:
    return {t for t in squash(name).split() if t not in _STOP and len(t) > 1}


def buyer_grade(orig: str | None, mod: str | None) -> str:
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
    if is_db_group(a) and is_db_group(b):
        return "db_group"  # DB reorganisation (Netz -> InfraGO) and its buyers
    return "mismatch"


def first(vals: list, cast=None):
    for v in vals:
        if cast is not None:
            try:
                return cast(v)
            except (TypeError, ValueError):
                continue
        return v
    return None


def tenders_of(notice: dict) -> int | None:
    codes = api.vals(notice, "received-submissions-type-code")
    vals = api.vals(notice, "received-submissions-type-val")
    for c, v in zip(codes, vals, strict=False):
        if c == "tenders":
            try:
                return int(float(v))
            except (TypeError, ValueError):
                return None
    return None


def main() -> None:
    mods = {m.get("publication-number"): m for m in api.load_raw(RAW / "DEU-modif-2025.json")}
    links = json.loads((RAW / "change_orders_links.json").read_text())
    eforms = (
        json.loads((RAW / "deu_orig_eforms.json").read_text())
        if (RAW / "deu_orig_eforms.json").exists()
        else {}
    )
    # Every eForms notice known locally: the award corpora first, then the
    # notices fetched for the links (contract notices, earlier modifications).
    notices: dict[str, dict] = {}
    for fname in ("DEU-awards-2024.json", "DEU-awards-2025.json"):
        for a in api.load_raw(RAW / fname):
            notices[a.get("publication-number")] = a
    for pub_, n in eforms.items():
        notices.setdefault(pub_, n)
    uuid_map = json.loads((RAW / "deu_uuid_map.json").read_text())
    proc_awards = json.loads((RAW / "deu_procedure_awards.json").read_text())

    def is_eforms_pub(pub: str) -> bool:
        if int(pub.split("-")[1]) >= 2024:
            return True
        p = RAW / "xml_de" / f"{pub}.xml"
        return p.exists() and is_eforms_xml(p.read_bytes())

    # Parse every downloaded XML once.
    parsed: dict[str, dict] = {}
    for p in sorted((RAW / "xml_de").glob("*.xml")):
        pub = p.stem
        if is_eforms_xml(p.read_bytes()):
            continue  # read through the search API instead
        try:
            parsed[pub] = parse_old_award(p.read_bytes())
        except Exception as e:  # noqa: BLE001
            parsed[pub] = {"error": str(e), "kind": "unknown"}

    # OJ reference map: contract-notice OJ -> award pubs.
    oj_to_award: dict[str, list[str]] = {}
    for pub, r in parsed.items():
        if r.get("kind") == "award":
            for oj in r.get("oj_refs", []):
                oj_to_award.setdefault(oj, []).append(pub)

    rows = []
    for link in links:
        m = mods.get(link["mod"])
        cause, _ = cause_of([j for j in api.vals(m, "modification-justification") if j])
        mv = first(
            [v for v in (mod_value(x) for x in api.vals(m, "tender-value")) if v is not None]
        )
        mod_buyer = (api.vals(m, "buyer-name") or [None])[0]
        row: dict = {
            "mod": link["mod"],
            "link": link["link"],
            "kind": link["kind"],
            "resolved": link.get("resolved"),
            "cause": cause,
            "mod_value": mv,
            "mod_buyer": mod_buyer,
        }
        pub = link.get("resolved")
        if pub is None:
            row["status"] = "unresolved_link"
            rows.append(row)
            continue
        if link["kind"] == "uuid" or is_eforms_pub(pub):
            target, route = resolve_award(pub, notices, proc_awards, uuid_map)
            row["route"] = route
            if target is None:
                row["status"] = "orig_missing" if route == "not_fetched" else "notice_no_award"
                row["orig_kind"] = notice_type(notices.get(pub, {}))
                rows.append(row)
                continue
            row["via_notice"] = route != "direct"
            orig = notices[target]
            if api.vals(orig, "winner-name") or parsed.get(target, {}).get("kind") != "award":
                row.update(eforms_award_fields(orig, target))
            else:
                # The chain ends at an old-form award: read it from its XML.
                row["notice_link"] = pub
                row.update(xml_award_fields(parsed[target], target, parsed))
        else:
            r = parsed.get(pub)
            if r is None:
                row["status"] = "xml_missing"
                rows.append(row)
                continue
            if r.get("error"):
                row["status"] = "xml_error"
                rows.append(row)
                continue
            row["via_notice"] = False
            if r.get("kind") != "award":
                # Step 2: follow the OJ reference to the award, if in corpus.
                target = None
                for oj in r.get("oj_self", []):
                    cands = oj_to_award.get(oj, [])
                    if len(cands) == 1:
                        target = cands[0]
                if target is None:
                    row.update(
                        {
                            "status": "notice_no_award",
                            "orig_kind": r.get("kind"),
                            "orig_buyer": None,
                        }
                    )
                    rows.append(row)
                    continue
                row["via_notice"] = True
                row["notice_link"] = pub
                pub = target
            row.update(xml_award_fields(parsed[pub], pub, parsed))
        row["buyer_match"] = buyer_grade(row.get("orig_buyer"), mod_buyer)
        row["value_kind"] = classify_mod_value(row.get("mod_value"), row.get("orig_value"))
        row["growth"] = (
            contract_growth(row["mod_value"], row["orig_value"])
            if (row.get("mod_value") and row.get("orig_value"))
            else None
        )
        # Freetext amounts: buyers often state the change or the new total
        # in words while the value field carries a stale copy.
        texts = " ".join(
            x
            for vals in (
                api.vals(m, "modification-description"),
                api.vals(m, "modification-reason-description"),
            )
            for x in vals
            if isinstance(x, str)
        )
        amounts = extract_amounts(texts)
        row["text_growth"] = text_growth(amounts, row.get("orig_value"))
        g = row_growth(row["growth"], row["text_growth"])
        row["growth_source"], row["growth_used"] = g if g else (None, None)
        row["text_amounts"] = [{"value": a["value"], "kind": a["kind"]} for a in amounts[:12]]
        if row.get("contractor"):
            norm = normalize_de_name(row["contractor"])
            row["company_key"] = company_key(norm["head"], norm["form_class"])
            # Postcode joined when the XML carried it (pre-eForms only).
            row["company_head"] = norm["head"]
            row["consortium"] = norm["consortium"]
        rows.append(row)

    # Postcodes are attributes, not part of the key: same-head rows with
    # different office postcodes are branches of one firm (step 6 finding:
    # e.g. Leonhard Weiss in 73037/74589/76316). The key stays head-only.
    for row in rows:
        pub = row.get("orig_pub") or (row.get("resolved") if row.get("status") == "ok" else None)
        r = parsed.get(pub, {}) if pub else {}
        for c in r.get("contractors", []) if isinstance(r, dict) else []:
            if c.get("officialname") == row.get("contractor") and c.get("postal_code"):
                row["postal_code"] = c["postal_code"]
                if c.get("town"):
                    row["contractor_town"] = c["town"]
                break

    ok = sum(1 for r in rows if r.get("status") == "ok")
    print(f"rows: {len(rows)}, ok: {ok}")
    from collections import Counter

    print("status:", dict(Counter(r.get("status") for r in rows)))
    print(
        "buyer_match (ok):",
        dict(Counter(r.get("buyer_match") for r in rows if r.get("status") == "ok")),
    )
    print(
        "value_kind (ok):",
        dict(Counter(r.get("value_kind") for r in rows if r.get("status") == "ok")),
    )
    OUT.write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    print(f"wrote {OUT}")


def eforms_award_fields(orig: dict, pub: str) -> dict:
    """Contract fields of an eForms award notice (search-API record)."""
    winners = api.vals(orig, "winner-name")
    wheads = {normalize_de_name(w)["head"] for w in winners}
    values = [v for v in (mod_value(x) for x in api.vals(orig, "tender-value")) if v is not None]
    return {
        "status": "ok",
        "orig_pub": pub,
        "orig_kind": "award",
        "orig_buyer": (api.vals(orig, "buyer-name") or [None])[0],
        "contractor": winners[0] if len(wheads) == 1 else None,
        "contractor_ambiguous": len(wheads) > 1,
        "n_contractor_heads": len(wheads),
        "orig_value": first(values),
        "orig_tenders": tenders_of(orig),
    }


def xml_award_fields(r: dict, pub: str, parsed: dict) -> dict:
    """Contract fields of an old-form award notice (parsed XML)."""
    names = [c.get("officialname") for c in r.get("contractors", []) if c.get("officialname")]
    # Ambiguity on normalised heads: one firm spelled two ways across lots
    # is not ambiguous (step 6 hand-check).
    heads = {normalize_de_name(n)["head"] for n in names}
    distinct_vals = {v for _, v, _ in r.get("val_totals", []) if v and v > 1.0}
    proc = [v for v in r.get("proc_totals", []) if v and v > 1.0]
    return {
        "status": "ok",
        "orig_pub": pub,
        "orig_kind": r.get("kind"),
        "orig_form": r.get("form"),
        "contractor": names[0] if len(heads) == 1 else None,
        "contractor_ambiguous": len(heads) > 1,
        "n_contractor_heads": len(heads),
        "orig_buyer": buyer_of_xml(pub, parsed),
        "orig_value": proc[0]
        if proc
        else (next(iter(distinct_vals)) if len(distinct_vals) == 1 else None),
        "orig_value_ambiguous": len(distinct_vals) > 1,
        "orig_tenders": r.get("n_tenders"),
    }


def buyer_of_xml(pub: str, parsed: dict) -> str | None:
    """Contracting-body name from a cached parse (recorded at download)."""
    r = parsed.get(pub, {})
    return r.get("contracting_buyer")


if __name__ == "__main__":
    main()
