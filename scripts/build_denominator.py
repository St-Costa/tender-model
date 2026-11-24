"""Scan the 2022-2023 monthly bulk packs (old R2.0.9 forms), one pass.

- Award notices (F03, F06) -> data/raw/deu_denominator.json, the
  denominator of the modified share (one row per notice, winning heads,
  an empty list when no winner is published).
- Modification notices (F20) -> data/raw/deu_f20_mods.json, the change
  orders of 2022-2023 that the search API returns without their link.
- The award XMLs are also cached in data/raw/xml_de/, so linking a
  modification to a 2022-2023 award needs no per-notice download.

Pre-screen by bytes (form, ISO_COUNTRY DE, a CPV 45*), then the tested
parsers in tender_model.old_award.

Usage: uv run python scripts/build_denominator.py
"""

from __future__ import annotations

import io
import json
import re
import tarfile
from pathlib import Path

from tender_model.change_checks import check_denominator
from tender_model.de_identity import normalize_de_name
from tender_model.old_award import AWARD_FORMS, MODIFICATION_FORMS, parse_f20, parse_old_award

ROOT = Path(__file__).resolve().parents[1]
BULK = ROOT / "data" / "raw" / "bulk"
OUT = ROOT / "data" / "raw" / "deu_denominator.json"
F20_OUT = ROOT / "data" / "raw" / "deu_f20_mods.json"
XML_DIR = ROOT / "data" / "raw" / "xml_de"

FORM_RX = re.compile(rb"<(F\d+)_2014\b[^>]*\bFORM=\"(\w+)\"")
CPV_RX = re.compile(rb'ORIGINAL_CPV CODE="45')


def screen(data: bytes) -> str | None:
    """Award form + German + any construction CPV (mirrors the 45* search)."""
    m = FORM_RX.search(data)
    if not m or m.group(2).decode() not in AWARD_FORMS | MODIFICATION_FORMS:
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
    mods: list[dict] = []
    XML_DIR.mkdir(parents=True, exist_ok=True)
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
            if form in MODIFICATION_FORMS:
                try:
                    mods.append(parse_f20(data))
                except Exception:  # noqa: BLE001
                    pass
                continue
            dest = XML_DIR / f"{pub}.xml"
            if not dest.exists():
                dest.write_bytes(data)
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
            # Awards without a published winner are kept (contractors []):
            # they enter the buyer-group rates, not the firm comparison.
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
        print(
            f"  files: {n_files}, screened: {n_screen}, awards: {len(awards)}, F20: {len(mods)}",
            flush=True,
        )
    check_denominator(awards)
    OUT.write_text(json.dumps(awards, ensure_ascii=False))
    F20_OUT.write_text(json.dumps(mods, ensure_ascii=False))
    print(f"files: {n_files}, awards kept: {len(awards)}, F20 modifications: {len(mods)}")


if __name__ == "__main__":
    main()
