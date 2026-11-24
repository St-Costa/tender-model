"""Step 8: download TED monthly bulk packages (2022-2023).

One tarball per month (~200 MB), sequential, skip-if-present with
size check, retry with backoff. TED fair use allows 3 concurrent
downloads; sequential stays well inside.
Usage: uv run python scripts/bulk_download.py [--from 2022-1 --to 2023-12]
Writes data/raw/bulk/{yyyy-mm}.tar.gz.
"""

from __future__ import annotations

import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BULK = ROOT / "data" / "raw" / "bulk"

BASE = "https://ted.europa.eu/packages/monthly"


def months(fr: str, to: str) -> list[str]:
    y0, m0 = map(int, fr.split("-"))
    y1, m1 = map(int, to.split("-"))
    out = []
    y, m = y0, m0
    while (y, m) <= (y1, m1):
        out.append(f"{y}-{m}")
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


def remote_size(url: str) -> int | None:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "tender-model/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            n = resp.getheader("Content-Length")
            return int(n) if n else None
    except Exception:
        return None


def main() -> None:
    args = sys.argv[1:]
    fr = args[args.index("--from") + 1] if "--from" in args else "2022-1"
    to = args[args.index("--to") + 1] if "--to" in args else "2023-12"
    BULK.mkdir(parents=True, exist_ok=True)
    for i, ym in enumerate(months(fr, to)):
        dest = BULK / f"{ym}.tar.gz"
        url = f"{BASE}/{ym}"
        size = remote_size(url)
        if dest.exists() and size and dest.stat().st_size == size:
            print(f"[{i + 1}] {ym} cached ({size // 1024 // 1024} MB)")
            continue
        print(f"[{i + 1}] GET {ym} ({size // 1024 // 1024 if size else '?'} MB)")
        for attempt in range(5):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "tender-model/1.0"})
                with urllib.request.urlopen(req, timeout=600) as resp, open(dest, "wb") as f:
                    while chunk := resp.read(1 << 20):
                        f.write(chunk)
                break
            except Exception as e:  # noqa: BLE001
                print(f"  attempt {attempt + 1} failed: {e}")
                time.sleep(10 * (attempt + 1))
        else:
            print(f"  FAILED {ym}")
        time.sleep(2)
    print("done")


if __name__ == "__main__":
    main()
