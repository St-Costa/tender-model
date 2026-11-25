"""Details the page needs that the local corpora lack (network, small).

- For the open contracts listed under each German lead: award date and
  title, from the search API (the award corpora carry neither).
- How many construction awards and modifications each country publishes
  per year (Germany against Sweden): Sweden publishes its awards but almost
  none of their changes, the reason this radar exists for Germany only.

Sequential, 1.5 s pause; details cached in data/raw/deu_lead_contracts.json.
Usage: uv run python scripts/fetch_lead_contracts.py (after
build_modification_share.py). Updates docs/output/change_orders.json.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from tender_model import ted_api as api
from tender_model.eforms_original import api_form

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "output" / "change_orders.json"
CACHE = RAW / "deu_lead_contracts.json"

FIELDS = ["publication-number", "publication-date", "winner-decision-date", "notice-title"]
COUNTRIES = ("DEU", "SWE")


def first_text(notice: dict, key: str) -> str | None:
    """A text field in English if published, else German, else any language."""
    v = notice.get(key)
    if isinstance(v, dict):
        for lang in ("eng", "deu", *v):
            if v.get(lang):
                x = v[lang]
                return x[0] if isinstance(x, list) else x
        return None
    return v[0] if isinstance(v, list) and v else v


def main() -> None:
    payload = json.loads(OUT.read_text())
    ms = payload["modification_share"]
    cache: dict = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    for lead in ms["leads"]["rows"]:
        for c in lead["contracts"]:
            pub = api_form(c["pub"])
            if pub not in cache:
                hits = api._post({"query": f'publication-number="{pub}"', "fields": FIELDS})
                time.sleep(api.PAUSE_SECONDS)
                n = next((x for x in hits.get("notices", []) if x["publication-number"] == pub), {})
                cache[pub] = {
                    "published": (api.vals(n, "publication-date") or [None])[0],
                    "decided": (api.vals(n, "winner-decision-date") or [None])[0],
                    "title": first_text(n, "notice-title"),
                }
            d = cache[pub]
            c["date"] = (d["decided"] or d["published"] or "")[:10] or None
            c["title"] = d["title"]
        lead["contracts"].sort(key=lambda c: c.get("date") or "", reverse=True)
    CACHE.write_text(json.dumps(cache, indent=1, ensure_ascii=False))

    years = ms["award_years"]
    counts: dict = {}
    for country in COUNTRIES:
        counts[country] = {"modifications": {}, "awards": {}}
        for y in years:
            for kind, build in (
                ("modifications", api.build_modif_query),
                ("awards", api.build_award_query),
            ):
                q = build(country, f"{y}0101", f"{y}1231")
                d = api._post({"query": q, "fields": ["publication-number"], "limit": 1})
                counts[country][kind][y] = d.get("totalNoticeCount")
                time.sleep(api.PAUSE_SECONDS)
    payload["published_by_country"] = counts
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    print(f"contracts detailed: {sum(len(x['contracts']) for x in ms['leads']['rows'])}")
    print(f"modifications per country: {counts}")


if __name__ == "__main__":
    main()
