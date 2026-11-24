"""Step 3: download the originals.

- Pre-eForms (publication year <= 2023): one XML per notice into
  data/raw/xml_de/, sequential with 1.5 s pause, 404s recorded.
- eForms (2024+): structured fields via the search API into
  data/raw/deu_orig_eforms.json (2025 awards already in DEU-awards-2025.json).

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

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
XML_DIR = RAW / "xml_de"
LINKS = RAW / "change_orders_links.json"
EFORMS_OUT = RAW / "deu_orig_eforms.json"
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


def main() -> None:
    rows = json.loads(LINKS.read_text())
    pubs = sorted({r["resolved"] for r in rows if r.get("resolved")})
    print(f"unique resolved pubs: {len(pubs)}")
    old = [p for p in pubs if int(p.split("-")[1]) <= 2023]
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

    todo = [p for p in new if p not in eforms and p not in have_2025]
    print(f"eForms to fetch via API: {len(todo)}")
    for i, pub in enumerate(todo):
        print(f"[api {i + 1}/{len(todo)}] {pub}")
        body = {
            "query": f'publication-number="{pub}"',
            "fields": EFORM_FIELDS,
            "limit": 5,
        }
        try:
            data = api._post(body)
        except Exception as e:  # noqa: BLE001
            print(f"  ERR {e}")
            summary["api_empty"].append(pub)
            time.sleep(api.PAUSE_SECONDS)
            continue
        notices = [n for n in data.get("notices", []) if n.get("publication-number") == pub]
        if notices:
            n = notices[0]
            n.pop("links", None)
            eforms[pub] = n
            summary["api_ok"] += 1
        else:
            summary["api_empty"].append(pub)
        time.sleep(api.PAUSE_SECONDS)

    EFORMS_OUT.write_text(json.dumps(eforms, indent=1, ensure_ascii=False))
    SUMMARY_OUT.write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
