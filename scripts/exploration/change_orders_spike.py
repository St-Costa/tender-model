"""Step 0 spike: 50 German originals linked from 2025 modifications (2021-2023).

Downloads XML to data/raw/xml_de/, parses R2.0.9 award forms (F03 etc.),
checks: contractor found, value semantics (mod value vs original value).

Usage: uv run python scripts/exploration/change_orders_spike.py [--n 50]
Writes data/raw/xml_de_spike.json
"""
import json
import re
import sys
import time
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
OUT_DIR = RAW / "xml_de"
OUT_JSON = RAW / "xml_de_spike.json"

sys.path.insert(0, str(ROOT / "src"))
from tender_model import ted_api as api  # noqa: E402
from tender_model.radar import mod_value, prev_links  # noqa: E402


def local(tag):
    return tag.split("}")[1] if "}" in tag else tag


def parse_old_award(xml_bytes):
    """Parse R2.0.9 F03/F12/F15 award XML. Returns dict with form, contractors, values, tenders."""
    root = ET.fromstring(xml_bytes)
    version = root.attrib.get("VERSION", "")
    doc_id = root.attrib.get("DOC_ID", "")
    form = form_lg = category = None
    for el in root.iter():
        if local(el.tag) == "FORM_SECTION":
            for c in list(el):
                form = local(c.tag)
                form_lg = c.attrib.get("LG", "")
                category = c.attrib.get("CATEGORY", "")
                break
            break
    # contractors: all CONTRACTOR blocks
    contractors = []
    for el in root.iter():
        if local(el.tag) == "CONTRACTOR":
            rec = {}
            for x in el.iter():
                n = local(x.tag)
                if n in ("OFFICIALNAME", "ADDRESS", "TOWN", "POSTAL_CODE", "E_MAIL"):
                    if (x.text or "").strip() and n not in rec:
                        rec[n.lower()] = (x.text or "").strip()
                elif n == "COUNTRY" and "country" not in rec:
                    rec["country"] = x.attrib.get("VALUE", "")
                elif n == "NATIONALID" and (x.text or "").strip():
                    rec["nationalid"] = (x.text or "").strip()
            # keep officialname + postcode
            if rec.get("officialname"):
                contractors.append(rec)
    # values: VAL_TOTAL (award) and PROCUREMENT_TOTAL (coded section)
    val_totals = []
    for el in root.iter():
        if local(el.tag) in ("VAL_TOTAL", "VAL_OBJECT"):
            try:
                val_totals.append((local(el.tag), float((el.text or "").strip()), el.attrib.get("CURRENCY", "")))
            except ValueError:
                pass
    proc_totals = []
    for el in root.iter():
        if local(el.tag) == "VALUE" and el.attrib.get("TYPE") == "PROCUREMENT_TOTAL":
            try:
                proc_totals.append(float((el.text or "").strip()))
            except ValueError:
                pass
    # tenders received: first NB_TENDERS_RECEIVED
    n_tenders = None
    for el in root.iter():
        if local(el.tag) == "NB_TENDERS_RECEIVED":
            try:
                n_tenders = int((el.text or "").strip())
                break
            except ValueError:
                pass
    # reference to earlier notice (contract notice -> award chain)
    ref_notice = None
    for el in root.iter():
        if local(el.tag) == "NO_DOC_OJS":
            # REF_NOTICE context: parent chain
            pass
    # simpler: regex on raw for REF_NOTICE block
    # number of awarded contracts
    n_awarded = sum(1 for el in root.iter() if local(el.tag) == "AWARDED_CONTRACT")
    return {
        "doc_id": doc_id,
        "version": version,
        "form": form,
        "form_lg": form_lg,
        "category": category,
        "contractors": contractors,
        "val_totals": val_totals,
        "proc_totals": proc_totals,
        "n_tenders": n_tenders,
        "n_awarded": n_awarded,
    }


def fetch_xml(pub, timeout=60):
    url = f"https://ted.europa.eu/en/notice/{pub}/xml"
    req = urllib.request.Request(url, headers={"User-Agent": "tender-model/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            raise
    raise RuntimeError(f"rate-limited for {pub}")


def main():
    import random
    seed = 42
    n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 50
    mods = api.load_raw(RAW / "DEU-modif-2025.json")
    pat = re.compile(r"^\d+-\d{4}$")
    pairs = []  # (pub, mod)
    seen = set()
    for m in mods:
        for link in prev_links(m.get("modification-previous-notice-identifier")):
            if pat.match(link) and link.split("-")[1] in ("2021", "2022", "2023"):
                if link not in seen:
                    seen.add(link)
                    pairs.append((link, m))
    pairs.sort(key=lambda x: x[0])
    rng = random.Random(seed)
    sample = rng.sample(pairs, min(n, len(pairs)))
    sample.sort(key=lambda x: x[0])
    print(f"candidate 2021-23 pubs: {len(pairs)}, spike n={len(sample)} (random seed {seed})")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, (pub, m) in enumerate(sample):
        dest = OUT_DIR / f"{pub}.xml"
        if dest.exists():
            data = dest.read_bytes()
            fetch_error = None
        else:
            print(f"[{i+1}/{len(sample)}] GET {pub}")
            try:
                data = fetch_xml(pub)
                dest.write_bytes(data)
                fetch_error = None
            except urllib.error.HTTPError as e:
                print(f"  HTTP {e.code}, recorded as failure")
                rows.append({"pub": pub, "fetch_error": f"HTTP {e.code}",
                             "mod_value": None, "mod_cause": [],
                             "buyer": None, "contractors": [],
                             "val_totals": [], "proc_totals": [],
                             "n_tenders": None, "n_awarded": 0,
                             "form": None, "version": None, "category": None,
                             "form_lg": None, "doc_id": pub})
                time.sleep(1.5)
                continue
            time.sleep(1.5)
        try:
            p = parse_old_award(data)
        except Exception as e:  # noqa: BLE001
            p = {"error": str(e), "doc_id": pub}
        mod_vals = [mod_value(v) for v in api.vals(m, "tender-value")]
        mod_vals = [v for v in mod_vals if v is not None]
        rows.append({
            "pub": pub,
            "mod_value": mod_vals[0] if mod_vals else None,
            "mod_cause": api.vals(m, "modification-justification"),
            "buyer": (api.vals(m, "buyer-name") or [None])[0],
            **p,
        })
    OUT_JSON.write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    # summary
    ok_contractor = sum(1 for r in rows if r.get("contractors"))
    forms = {}
    for r in rows:
        forms[r.get("form")] = forms.get(r.get("form"), 0) + 1
    with_tenders = sum(1 for r in rows if r.get("n_tenders") is not None)
    with_val = sum(1 for r in rows if r.get("val_totals"))
    with_proc = sum(1 for r in rows if r.get("proc_totals"))
    print(f"\ncontractor found: {ok_contractor}/{len(rows)}")
    print(f"forms: {forms}")
    print(f"n_tenders present: {with_tenders}/{len(rows)}")
    print(f"VAL_TOTAL present: {with_val}/{len(rows)}, PROC_TOTAL present: {with_proc}/{len(rows)}")
    # value semantics: compare mod_value vs original values
    print("\npub | mod_value | VAL_TOTALs | PROC_TOTALs | n_tenders | contractor")
    for r in rows:
        ct = r["contractors"][0]["officialname"][:30] if r.get("contractors") else "-"
        print(f"{r['pub']} | {r['mod_value']} | {r.get('val_totals')} | {r.get('proc_totals')} | {r.get('n_tenders')} | {ct}")
    print(f"\nCHECK contractor>=90%: {'PASS' if ok_contractor/len(rows) >= 0.9 else 'FAIL'}")
    print(f"wrote {OUT_JSON} + {OUT_DIR}/")


if __name__ == "__main__":
    main()
