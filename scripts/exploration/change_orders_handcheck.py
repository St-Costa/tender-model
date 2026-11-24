"""Step 5: hand-check 20 modifications against the readable pages.

Samples 8 change + 6 copy + 2 new_total + 4 unknown from parsed rows,
fetches the readable rendering (…/notice/{id}/html) and prints the
notice-level value plus the section-7 change description, for a human
verdict per case. Sequential, ~1 s pause.
"""
import json
import random
import re
import sys
import time
import urllib.request

sys.path.insert(0, "src")
from tender_model import ted_api as api  # noqa: E402

rows = json.load(open("data/raw/change_orders_parsed.json"))
ok = [
    r
    for r in rows
    if r.get("status") == "ok" and r.get("buyer_match") in ("exact", "prefix", "db_group", "tokens", "alias")
]
by_kind: dict = {}
for r in ok:
    by_kind.setdefault(r.get("value_kind"), []).append(r)
rng = random.Random(11)
want = {"change": 8, "copy": 6, "new_total": 2, "unknown": 4}
sample = []
for kind, n in want.items():
    pool = by_kind.get(kind, [])
    print(f"{kind}: pool {len(pool)}")
    sample += rng.sample(pool, min(n, len(pool)))


def readable(pub):
    url = f"https://ted.europa.eu/en/notice/{pub}/html"
    req = urllib.request.Request(url, headers={"User-Agent": "tender-model/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read().decode("utf-8", "replace")
    text = re.sub(r"<script.*?</script>", "", data, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text)


for i, r in enumerate(sample):
    time.sleep(1.0)
    try:
        text = readable(r["mod"])
    except Exception as e:  # noqa: BLE001
        print(f"[{i + 1}] {r['mod']} FETCH FAIL {e}")
        continue
    j = text.find("7. Modification")
    sec = text[j : j + 1800] if j > 0 else text[:500]
    print(f"[{i + 1}] mod {r['mod']} -> {r.get('orig_pub') or r.get('resolved')}")
    print(f"    kind={r['value_kind']} mod_value={r.get('mod_value')} orig_value={r.get('orig_value')}")
    print(f"    page: {sec[:1500]}")
    print()
