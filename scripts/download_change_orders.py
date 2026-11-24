"""Step 3: download the originals.

- Pre-eForms (publication year <= 2023): one XML per notice into
  data/raw/xml_de/, sequential with 1.5 s pause, 404s recorded.
- eForms (2024+, and late-2023 notices whose XML is eForms): structured
  fields via the search API into data/raw/deu_orig_eforms.json (2024-2025
  awards already in the DEU-awards corpora). Links that land on an earlier
  modification or on a contract notice are followed to the award
  (tender_model.eforms_original); the UUID and procedure lookups are cached
  in deu_uuid_map.json and deu_procedure_awards.json.

Reads data/raw/change_orders_links.json (steps 1-2).
Usage: uv run python scripts/download_change_orders.py
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

from tender_model import ted_api as api
from tender_model.eforms_original import AWARD_TYPES, UUID, api_form, is_eforms_xml, notice_type
from tender_model.radar import prev_links

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
XML_DIR = RAW / "xml_de"
LINKS = RAW / "change_orders_links.json"
EFORMS_OUT = RAW / "deu_orig_eforms.json"
UUID_OUT = RAW / "deu_uuid_map.json"
PROC_OUT = RAW / "deu_procedure_awards.json"
SUMMARY_OUT = RAW / "change_orders_download.json"

EFORM_FIELDS = [
    "publication-number",
    "notice-type",
    "buyer-name",
    "winner-name",
    "winner-identifier",
    "tender-value",
    "tender-value-cur",
    "received-submissions-type-code",
    "received-submissions-type-val",
    "estimated-value-lot",
    "procedure-identifier",
    "modification-previous-notice-identifier",
]


def fetch_xml(pub: str) -> bytes | None:
    url = f"https://ted.europa.eu/en/notice/{pub}/xml"
    req = urllib.request.Request(url, headers={"User-Agent": "tender-model/1.0"})
    for _ in range(5):
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 429:
                time.sleep(5)
                continue
            raise
    raise RuntimeError(f"rate-limited for {pub}")


def is_eforms_xml_file(path: Path) -> bool:
    return path.exists() and is_eforms_xml(path.read_bytes())


def search(query: str, limit: int = 5) -> list[dict]:
    try:
        data = api._post({"query": query, "fields": EFORM_FIELDS, "limit": limit})
    except urllib.error.HTTPError as e:
        if e.code != 400:
            raise
        print(f"  400 for {query}: {e.read()[:200]!r}")
        data = {}
    time.sleep(api.PAUSE_SECONDS)
    out = data.get("notices", [])
    for n in out:
        n.pop("links", None)
    return out


def fetch_one(pub: str) -> dict | None:
    pub = api_form(pub)
    hits = [n for n in search(f'publication-number="{pub}"') if n.get("publication-number") == pub]
    return hits[0] if hits else None


def resolve_uuid(uuid: str) -> str | None:
    hits = search(f"notice-identifier={uuid}")
    return hits[0].get("publication-number") if hits else None


def fetch_procedure_awards(proc: str) -> dict[str, dict]:
    hits = search(f'procedure-identifier="{proc}"', limit=50)
    return {n["publication-number"]: n for n in hits if notice_type(n) in AWARD_TYPES}


def main() -> None:
    rows = json.loads(LINKS.read_text())
    pubs = sorted({r["resolved"] for r in rows if r.get("resolved")})
    # F20 modifications name their contractor; their originals before 2022
    # (not in the bulk packs) are not worth a per-notice download.
    eforms_linked = {r["resolved"] for r in rows if r.get("resolved") and r.get("source") != "f20"}
    print(f"unique resolved pubs: {len(pubs)}")
    old = [
        p
        for p in pubs
        if int(p.split("-")[1]) <= 2023 and (p in eforms_linked or int(p.split("-")[1]) >= 2022)
    ]
    new = [p for p in pubs if int(p.split("-")[1]) >= 2024]
    print(f"pre-eForms (XML): {len(old)}, eForms (API): {len(new)}")

    XML_DIR.mkdir(parents=True, exist_ok=True)
    summary: dict = {"xml_ok": 0, "xml_404": 0, "xml_cached": 0, "api_ok": 0, "api_empty": []}
    eforms: dict = {}
    if EFORMS_OUT.exists():
        eforms = json.loads(EFORMS_OUT.read_text())
    have_2025 = {a.get("publication-number") for a in api.load_raw(RAW / "DEU-awards-2025.json")}

    for i, pub in enumerate(old):
        dest = XML_DIR / f"{pub}.xml"
        if dest.exists() and dest.stat().st_size > 0:
            summary["xml_cached"] += 1
            continue
        print(f"[xml {i + 1}/{len(old)}] {pub}")
        data = fetch_xml(pub)
        time.sleep(api.PAUSE_SECONDS)
        if data is None:
            summary["xml_404"] += 1
            continue
        dest.write_bytes(data)
        summary["xml_ok"] += 1

    # eForms originals: 2024+ and the late-2023 notices whose cached XML is
    # eForms (the old-form parser cannot read them), plus everything needed
    # to reach the award: earlier modifications and procedure awards.
    eforms_pubs = list(new) + [p for p in old if is_eforms_xml_file(XML_DIR / f"{p}.xml")]
    print(f"eForms originals: {len(eforms_pubs)} ({len(eforms_pubs) - len(new)} from 2023)")
    corpora = {p for p in have_2025} | {
        a.get("publication-number")
        for f in ("DEU-awards-2023q4.json", "DEU-awards-2024.json")
        for a in api.load_raw(RAW / f)
    }
    uuid_map: dict = json.loads(UUID_OUT.read_text()) if UUID_OUT.exists() else {}
    for r in rows:
        if r.get("kind") == "uuid" and r.get("resolved"):
            uuid_map.setdefault(r["base"], r["resolved"])
    proc_awards: dict = json.loads(PROC_OUT.read_text()) if PROC_OUT.exists() else {}

    queue = list(eforms_pubs)
    seen: set[str] = set()
    while queue:
        pub = api_form(queue.pop())
        if pub in seen or pub in corpora:
            continue
        seen.add(pub)
        n = eforms.get(pub)
        if (
            n is None
            or "notice-type" not in n
            or (notice_type(n) not in AWARD_TYPES and "procedure-identifier" not in n)
        ):
            n = fetch_one(pub)
            if n is None:
                summary["api_empty"].append(pub)
                continue
            eforms[pub] = n
            summary["api_ok"] += 1
            if summary["api_ok"] % 50 == 0:
                EFORMS_OUT.write_text(json.dumps(eforms, indent=1, ensure_ascii=False))
        kind = notice_type(n) or ""
        if kind == "can-modif":
            for link in prev_links(n.get("modification-previous-notice-identifier")):
                if m := UUID.match(link):
                    base = m.group(1).lower()
                    if base not in uuid_map:
                        uuid_map[base] = resolve_uuid(base)
                    link = uuid_map[base]
                if link:
                    queue.append(link)
        elif kind.startswith(("cn-", "pin-")):
            proc = api.vals(n, "procedure-identifier")
            if proc and proc[0] not in proc_awards:
                awards = fetch_procedure_awards(proc[0])
                proc_awards[proc[0]] = sorted(awards)
                eforms.update(awards)
    print(f"procedures queried: {len(proc_awards)}, uuids known: {len(uuid_map)}")
    # A chain can end at an old-form award (2023 or earlier), whose winner
    # the search API does not return: fetch its XML like the direct links.
    for pub, n in sorted(eforms.items()):
        num, year = pub.split("-")
        dest = XML_DIR / f"{int(num):06d}-{year}.xml"
        if (
            int(pub.split("-")[1]) <= 2023
            and notice_type(n) in AWARD_TYPES
            and not api.vals(n, "winner-name")
            and not dest.exists()
        ):
            data = fetch_xml(pub)
            time.sleep(api.PAUSE_SECONDS)
            if data is not None:
                dest.write_bytes(data)
                summary["xml_ok"] += 1
    UUID_OUT.write_text(json.dumps(uuid_map, indent=1))
    PROC_OUT.write_text(json.dumps(proc_awards, indent=1))

    EFORMS_OUT.write_text(json.dumps(eforms, indent=1, ensure_ascii=False))
    SUMMARY_OUT.write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
