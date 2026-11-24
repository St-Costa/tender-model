"""Steps 1-2: resolve every modification link to an original notice.

- Publication numbers (e.g. 458074-2022): direct.
- UUIDs (e.g. bbc5db3f-...-01): the previous notice's eForms notice-id
  plus a lot suffix; strip the suffix and resolve via
  notice-identifier=<uuid> in the search API (step 0 finding).
- Links landing on contract notices (F02 etc.) are flagged for step 2;
  where no award is found the modification stays unattributed.

Usage: uv run python scripts/resolve_change_orders.py
Writes data/raw/change_orders_links.json. Network: ~441 API queries,
sequential with 1.5 s pause.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from tender_model import ted_api as api
from tender_model.radar import prev_links

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = RAW / "change_orders_links.json"

PUB = re.compile(r"^\d+-\d{4}$")
UUID = re.compile(
    r"^([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})(-\d+)?$",
    re.I,
)


def resolve_uuid(uuid: str) -> str | None:
    body = {
        "query": f"notice-identifier={uuid}",
        "fields": ["publication-number", "notice-type", "buyer-name"],
        "limit": 5,
    }
    data = api._post(body)
    notices = data.get("notices", [])
    if notices:
        return notices[0].get("publication-number")
    return None


def main() -> None:
    mods = api.load_raw(RAW / "DEU-modif-2025.json")
    uuids: dict[str, str | None] = {}
    rows = []
    for m in mods:
        for link in prev_links(m.get("modification-previous-notice-identifier")):
            if PUB.match(link):
                rows.append(
                    {
                        "mod": m.get("publication-number"),
                        "link": link,
                        "kind": "pub",
                        "resolved": link,
                    }
                )
            elif mm := UUID.match(link):
                uuids.setdefault(mm.group(1).lower(), None)
                rows.append(
                    {
                        "mod": m.get("publication-number"),
                        "link": link,
                        "kind": "uuid",
                        "base": mm.group(1).lower(),
                    }
                )
            else:
                rows.append(
                    {
                        "mod": m.get("publication-number"),
                        "link": link,
                        "kind": "other",
                        "resolved": None,
                    }
                )
    print(f"mods: {len(mods)}, links: {len(rows)}, unique uuids: {len(uuids)}")
    cache: dict = {}
    if OUT.exists():
        for r in json.loads(OUT.read_text()):
            if r.get("base") and r.get("resolved"):
                cache[r["base"]] = r["resolved"]
    todo = [u for u in uuids if u not in cache]
    print(f"cached uuids: {len(cache)}, to resolve: {len(todo)}")
    for i, u in enumerate(todo):
        try:
            cache[u] = resolve_uuid(u)
        except Exception as e:  # noqa: BLE001
            print(f"  {u} ERR {e}")
            cache[u] = None
        print(f"[{i + 1}/{len(todo)}] {u} -> {cache[u]}")
        time.sleep(api.PAUSE_SECONDS)
    for r in rows:
        if r["kind"] == "uuid":
            r["resolved"] = cache.get(r["base"])
    ok = sum(1 for r in rows if r.get("resolved"))
    print(f"resolved: {ok}/{len(rows)}")
    OUT.write_text(json.dumps(rows, indent=1))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
