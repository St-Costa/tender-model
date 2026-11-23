# Data pipeline: TED → `data/` → DuckDB

Regenerable end to end. Raw TED responses are cached so analysis never
re-downloads; derived tables are rebuilt from the cache.

## Commands

```bash
uv run python scripts/build_dataset.py --all            # download + build
uv run python scripts/build_dataset.py --skip-download  # rebuild DB from data/raw/
uv run python scripts/build_dataset.py --download-only  # only refresh data/raw/
```

## Layout

- `data/raw/SWE-awards-{2023,2024,2025,2026}.json` — Swedish construction
  awards, one file per year (2026 frozen at 23 Nov 2026, the feasibility date).
- `data/raw/{SWE,BEL,NLD,POL,ESP,FRA,DEU}-awards-2025.json` — 7-country
  2025 corpus for the Europe dispersion work (Day 3).
- `data/raw/DEU-modif-2025.json` — German 2025 contract modifications (Day 6 demo).
- `data/raw/download_summary.json`, `build_summary.json` — lineage: what was
  downloaded when, filter counts.
- `data/ted.duckdb` — derived tables (gitignored):
  - `tenders`, `bids` — usable Swedish tenders only (filter below).
  - `europe` — one row per 2025 notice with n bidders + lowest/highest/
    estimate/winner value when present.

## TED etiquette

Sequential requests, 1.5 s pause between pages, exponential backoff on 429
(see `src/tender_model/ted_api.py`). Max 250 notices per page, ITERATION mode.

## Usable-tender filter (Sweden bid-win)

Implemented in `src/tender_model/tenders.py`, tested in
`tests/test_tenders.py`. A notice is usable iff all hold:

1. single lot (`result-lot-identifier` has ≤1 distinct value; multi-lot
   notices need per-lot XML — excluded for now, counted in `build_summary.json`),
2. not a framework agreement,
3. exactly one winner and the winner is among the tenderers,
4. ≥2 tenderers,
5. reported tender count present and within ±1 of the name list
   (the ±1 absorbs split/merged name spellings).

Placeholders (0, 0.01) are treated as missing values.

## Company identity

Key: Swedish organisation number when published; fallback: normalised name
(lower-case, strip AB/Aktiebolag/(publ), collapse spaces). Group companies
(Peab Sverige, Peab Anläggning, …) stay separate in the model and are rolled
up only in the account list. Bankruptcy gate: not yet enforced — source
chosen (Bolagsverket valuable datasets + SCB cross-check, see research notes);
until wired, briefs carry the explicit limit.

## Multi-lot recovery (run after the build)

`uv run python scripts/recover_multilot.py` fetches missing eForms XML into
`data/raw/xml/` (1.5 s pause, same etiquette), parses per-lot bidder sets
(`src/tender_model/multilot.py`, tested) and inserts unambiguous lots as
`{pub}#{lot}`. Never re-run `build_dataset.py --skip-download` afterwards:
it rebuilds `tenders`/`bids` from raw JSON and would wipe the recovered
lots (raw JSON has no per-lot bidders).

## Reproducibility

`download_summary.json` records per-file notice counts; `build_summary.json`
records raw → usable conversion and rejection reasons. Every figure in later
docs must be traceable to these two files plus the frozen raw cache.
