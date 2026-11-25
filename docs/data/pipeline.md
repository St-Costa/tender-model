# Data pipeline: TED → `data/` → DuckDB → outputs

Regenerable end to end. Raw TED responses are cached, so the analysis never
downloads the same thing twice; derived tables and every published figure
are rebuilt from the cache.

## Run everything

```bash
uv run python scripts/build_dataset.py --download-only   # award + modification notices → data/raw/
uv run python scripts/recover_multilot.py                # XML of multi-lot notices → data/raw/xml/
uv run python scripts/build_dataset.py --skip-download   # → data/ted.duckdb
uv run python scripts/company_status.py                  # Bolagsverket bulk file → table company_status
uv run python scripts/validate_model.py                  # → docs/model/validation.json
uv run python scripts/run_crowding_test.py               # → docs/model/crowding.json
uv run python scripts/run_crowding_candidates.py         # → docs/model/crowding_candidates.json (Test 3)
uv run python scripts/forward_test.py                    # → docs/model/forward_test.json
uv run python scripts/fit_hierarchical.py                # → docs/model/hierarchical.json (≈ minutes)
uv run python scripts/europe_dispersion.py               # → docs/model/europe.json (≈ 5 min, bootstrap)
uv run python scripts/europe_cost.py                     # → docs/model/europe_cost.json
uv run python scripts/build_accounts.py                  # → docs/output/accounts.json, briefs/
uv run python scripts/build_radar.py                     # → docs/output/radar.json
uv run python scripts/bulk_download.py                   # monthly packs 2022-2023 → data/raw/bulk/ (≈ 5 GB)
uv run python scripts/build_denominator.py               # bulk scan: awards → deu_denominator.json, F20 modifications → deu_f20_mods.json, award XMLs → xml_de/
uv run python scripts/fetch_deu_awards.py                # eForms awards Oct 2023 to today → data/raw/DEU-awards-*.json (files listed in tender_model.de_corpora)
uv run python scripts/fetch_deu_modifs.py                # eForms modifications Oct 2023 to today → data/raw/DEU-modif-*.json
uv run python scripts/resolve_change_orders.py           # links of every modification → data/raw/change_orders_links.json
uv run python scripts/download_change_orders.py          # missing originals (follows links to the award)
uv run python scripts/parse_change_orders.py             # → data/raw/change_orders_parsed.json (stops on failed checks)
uv run python scripts/build_change_orders.py             # → docs/output/change_orders.json, change-orders/
uv run python scripts/build_modification_share.py        # share modified per firm against its buyers → change_orders.json
uv run python scripts/fetch_publication_counts.py       # awards and change orders published by Germany and Sweden → change_orders.json
uv run python scripts/fetch_deu_corrections.py           # German contract notices, every version → data/raw/DEU-cn-*.json
uv run python scripts/build_corrections.py               # → docs/output/corrections.json
uv run python scripts/weekly_signal.py                   # → docs/output/weekly_signal.*, forecasts/
uv run python scripts/fit_propensity.py                  # → docs/model/propensity.json
uv run python scripts/run_propensity_candidates.py       # → docs/model/propensity_candidates.json (Test 4)
uv run python scripts/propensity_forward.py              # → docs/model/propensity_forward.json (Test 4, forward)
uv run python scripts/build_call_list.py                 # → docs/output/call_list.json
uv run python scripts/build_page.py                      # → docs/output/index.html
```

Only the first two steps, the two forward tests, the weekly signal and
`fetch_deu_corrections.py` touch the network. Everything else reads `data/`.

## Layout

- `data/raw/SWE-awards-{2023..2026}.json`: Swedish construction award notices
  (CPV 45), one file per year; 2026 frozen at 23 Nov 2026.
- `data/raw/{BEL,NLD,POL,ESP,FRA,DEU}-awards-2025.json`: the European corpus
  (Sweden's 2025 file is reused, not downloaded twice).
- `data/raw/DEU-modif-2025.json`: German contract modifications.
- `data/raw/xml/{publication-number}.xml`: full eForms XML of the 445
  multi-lot Swedish notices.
- `data/raw/SWE-awards-forward-*.json`, `SWE-cn-*.json`: awards published
  after the freeze (forward test) and competition notices (weekly signal).
- `data/raw/download_summary.json`, `build_summary.json`: lineage, filter
  counts, identity resolution counts.
- `data/ted.duckdb` (gitignored):

| Table | One row per | Used by |
|---|---|---|
| `tenders` | usable Swedish tender (or recovered lot `{pub}#{lot}`) | bid-win model, accounts |
| `bids` | bidder in a usable tender: resolved firm, normalised name, published spelling, organisation number | bid-win model, accounts |
| `firms` | resolved company: display name, organisation number, bids, wins | every output that shows a name |
| `notices_se` | Swedish award notice, any kind, with ex-ante fields and the number of tenders received | crowding model |
| `company_status` | company: active / not active / unknown in Bolagsverket's register, reason, date | account list |
| `europe` | 2025 award notice in seven countries: bidders, lowest/highest/winning bid, estimate | Europe |

## Usable-tender filter (Swedish bid-win model)

Implemented in `src/tender_model/tenders.py`, tested in
`tests/test_tenders.py`. A single-lot notice is usable if all hold:

1. not a framework agreement;
2. exactly one winner, and the winner is among the tenderers;
3. at least two tenderers;
4. the reported number of tenders is present and within ±1 of the number of
   tenderer names (the ±1 absorbs one name spelled two ways).

Multi-lot notices: per-lot bidder sets come from the XML
(`src/tender_model/multilot.py`, tested). A lot is kept only if its winner
is unambiguous: exactly one bidder shares an organisation number with the
notice's winners, or, failing that, exactly one bidder's name matches. This
keeps 355 lots from 445 notices and drops 1,084 ambiguous ones. The kept
lots lean towards smaller, specialised lots where one firm won; that
selection is stated wherever recovered lots are used.

## Company identity

Done once, after every bid is loaded (`resolve_firms` in
`src/tender_model/db.py`, tested in `tests/test_identity.py`):

1. Names are normalised: HTML entities decoded, lower case, apostrophes and
   the suffixes AB / Aktiebolag / (publ) removed.
2. Organisation numbers are canonicalised to `NNNNNN-NNNN` (notices write
   them with or without hyphen, or as a VAT number `SE…01`).
3. Every spelling that shares an organisation number is one company, keyed
   by its most frequent normalised name. A name without a number joins a
   numbered company only if that name belongs to exactly one.
4. Two bids by the same company in one tender become one; the tender's
   bidder count and winner are updated.
5. The display name is the most frequent published spelling, with ALL CAPS
   softened ("JSB CONSTRUCTION AB" → "JSB Construction AB").

Result: 1,418 spellings → 1,320 companies. Examples: NCC Sverige appeared
under five spellings; SSEA Svensk Samverkansentreprenadaktiebolag and Hent
Sverige share one number.

Companies of the same group with different numbers (Peab Sverige, Peab
Anläggning, Peab Asfalt) stay separate: they are different legal entities
and bid differently. The account list puts national groups in their own
table.

## Company status

Checked against Bolagsverket's bulk file (downloaded by hand to
`data/raw/registry/`); companies that are not active are left off the
account list. Rules and codes: [company-status.md](company-status.md).

## TED etiquette

Sequential requests, 1.5 s pause between pages, exponential backoff on HTTP
429 (`src/tender_model/ted_api.py`). At most 250 notices per page, ITERATION
pagination.
