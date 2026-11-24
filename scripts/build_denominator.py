"""Step 8: denominator — every German construction award of 2022-2023.

Reads data/raw/bulk/{yyyy-m}.tar.gz. Two stages: a byte-regex pre-screen
(award form, ISO_COUNTRY DE, first CPV 45*) then the tested R2.0.9 parser.
Units are award notices (one row per notice per winning head), consistent
with the numerator's distinct-contracts-per-contractor counts.

Usage: uv run python scripts/build_denominator.py
Writes data/raw/deu_denominator.json (list of award rows).
"""

from __future__ import annotations

import io
import json
import re
import tarfile
from pathlib import Path

from tender_model.de_identity import normalize_de_name
from tender_model.old_award import AWARD_FORMS, parse_old_award

ROOT = Path(__file__).resolve().parents[1]
BULK = ROOT / "data" / "raw" / "bulk"
OUT = ROOT / "data" / "raw" / "deu_denominator.json"

FORM_RX = re.compile(rb"<(F\d+)_2014\b[^>]*\bFORM=\"(\w+)\"")
CPV_RX = re.compile(rb'ORIGINAL_CPV CODE="45')


def screen(data: bytes) -> str | None:
    """Award form + German + any construction CPV (mirrors the 45* search)."""
    m = FORM_RX.search(data)
    if not m or m.group(2).decode() not in AWARD_FORMS:
        return None
    if b'ISO_COUNTRY VALUE="DE"' not in data:
        return None
    if not CPV_RX.search(data):
        return None
    return m.group(2).decode()


def pub_of(name: str) -> str | None:
    m = re.fullmatch(r"(\d+)_(\d{4})\.xml", Path(name).name)
    # Bulk packs pad to 8 digits (00287858_2022.xml = 287858-2022);
    # canonical publication numbers are 6 digits (039195-2022).
    return f"{int(m.group(1)):06d}-{m.group(2)}" if m else None


def iter_xmls(tar_path: Path):
    """Yield (name, bytes) for every notice XML, descending into nested
    daily packages (late-2023 monthly packs nest one tar.gz per day)."""
    with tarfile.open(tar_path, "r:gz") as tf:
        for member in tf:
            if member.name.endswith(".tar.gz"):
                f = tf.extractfile(member)
                if f is None:
                    continue
                try:
                    inner = tarfile.open(mode="r:*", fileobj=io.BytesIO(f.read()))
                except tarfile.TarError:
                    continue
                for m2 in inner:
                    if m2.isfile() and m2.name.endswith(".xml"):
                        ff = inner.extractfile(m2)
                        if ff is not None:
                            yield m2.name, ff.read()
                inner.close()
            elif member.isfile() and member.name.endswith(".xml"):
                f = tf.extractfile(member)
                if f is not None:
                    yield member.name, f.read()


def main() -> None:
    awards: list[dict] = []
    n_files = n_screen = 0
    for tar_path in sorted(BULK.glob("*.tar.gz")):
        print(f"scanning {tar_path.name} ...", flush=True)
        for name, data in iter_xmls(tar_path):
            pub = pub_of(name)
            if pub is None:
                continue
            n_files += 1
            form = screen(data)
            if form is None:
                continue
            n_screen += 1
            try:
                r = parse_old_award(data)
            except Exception:  # noqa: BLE001
                continue
            heads = {}
            for c in r.get("contractors", []):
                if c.get("officialname"):
                    norm = normalize_de_name(c["officialname"])
                    heads.setdefault(
                        norm["head"] + "|" + norm["form_class"],
                        {
                            "name": c["officialname"],
                            "head": norm["head"],
                            "class": norm["form_class"],
                            "consortium": norm["consortium"],
                        },
                    )
            if not heads:
                continue
            vals = {v for _, v, _ in r.get("val_totals", []) if v and v > 1.0}
            awards.append(
                {
                    "pub": pub,
                    "form": form,
                    "buyer": r.get("contracting_buyer"),
                    "contractors": sorted(heads.values(), key=lambda x: x["name"]),
                    "value": next(iter(vals)) if len(vals) == 1 else None,
                    "tenders": r.get("n_tenders"),
                }
            )
        print(f"  files: {n_files}, screened: {n_screen}, kept: {len(awards)}", flush=True)
    OUT.write_text(json.dumps(awards, ensure_ascii=False))
    print(f"files: {n_files}, awards kept: {len(awards)}, wrote {OUT}")


if __name__ == "__main__":
    main()
