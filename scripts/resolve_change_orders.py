"""Steps 1-2: resolve every modification link to an original notice.

- Publication numbers (e.g. 458074-2022): direct.
- UUIDs (e.g. bbc5db3f-...-01): the previous notice's eForms notice-id
  plus a lot suffix; strip the suffix and resolve via
  notice-identifier=<uuid> in the search API (step 0 finding).
- Links landing on contract notices (F02 etc.) are flagged for step 2;
  where no award is found the modification stays unattributed.

Sources, one row per modification (a publication number appears once):
- eForms modifications from the search API (DEU-modif-*.json, late 2023
  to 2025), kept only when they carry a previous-notice link;
- old-form F20 modifications of 2022-2023 from the bulk packs
  (deu_f20_mods.json), whose reference to the modified contract's notice
  is a publication number.

Usage: uv run python scripts/resolve_change_orders.py
Writes data/raw/change_orders_links.json. Network: one API query per new
UUID, sequential with 1.5 s pause.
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


def padded(pub: str) -> str:
    """Six-digit form used for cached XML files (005243-2022)."""
    num, year = pub.split("-")
    return f"{int(num):06d}-{year}"


def api_pub(pub: str) -> str:
    """Bulk numbers are zero-padded (005243-2022), API numbers are not."""
    num, year = pub.split("-")
    return f"{int(num)}-{year}"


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


EFORMS_MODS = ("DEU-modif-2023q4.json", "DEU-modif-2024.json", "DEU-modif-2025.json")


def main() -> None:
    all_eforms = [m for f in EFORMS_MODS for m in api.load_raw(RAW / f)]
    mods = [m for m in all_eforms if prev_links(m.get("modification-previous-notice-identifier"))]
    seen = {m.get("publication-number") for m in mods}
    uuids: dict[str, str | None] = {}
    rows = []
    f20 = json.loads((RAW / "deu_f20_mods.json").read_text())
    for m in f20:
        if not m.get("pub") or api_pub(m["pub"]) in seen:
            continue
        seen.add(api_pub(m["pub"]))
        rows.append(
            {
                "mod": m["pub"],
                "source": "f20",
                "link": m.get("link"),
                "kind": "pub" if m.get("link") else "other",
                "resolved": padded(m["link"]) if m.get("link") else None,
            }
        )
    for m in mods:
        for link in prev_links(m.get("modification-previous-notice-identifier")):
            if PUB.match(link):
                rows.append(
                    {
                        "mod": m.get("publication-number"),
                        "source": "eforms",
                        "link": link,
                        "kind": "pub",
                        "resolved": padded(link),
                    }
                )
            elif mm := UUID.match(link):
                uuids.setdefault(mm.group(1).lower(), None)
                rows.append(
                    {
                        "mod": m.get("publication-number"),
                        "source": "eforms",
                        "link": link,
                        "kind": "uuid",
                        "base": mm.group(1).lower(),
                    }
                )
            else:
                rows.append(
                    {
                        "mod": m.get("publication-number"),
                        "source": "eforms",
                        "link": link,
                        "kind": "other",
                        "resolved": None,
                    }
                )
    # eForms modifications without a link (and not published as F20 either)
    # stay in the table as unlinked, so totals and link rates are complete.
    for m in all_eforms:
        pub = m.get("publication-number")
        if pub not in seen:
            seen.add(pub)
            rows.append(
                {"mod": pub, "source": "eforms", "link": None, "kind": "none", "resolved": None}
            )
    print(f"mods: {len(seen)}, links: {len(rows)}, unique uuids: {len(uuids)}")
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
