# Change orders in Germany: plan to finish the analysis

Status: appendix only (counts by declared cause and by buyer,
`scripts/build_radar.py`). This document lists everything needed to turn it
into a contractor- and buyer-level analysis, including the heavy steps, so
the work can start from here.

## Why it matters

Germany publishes contract modifications on TED, each with the buyer's
declared reason and a link to the original contract. Who generates change
orders, on which contracts, for which reasons, and how much they grow the
contract value is information close to what construction teams analyse
when they manage contracts. Sweden publishes almost none (1 in 2025).

## What is known (measured on 23–24 Nov 2026)

| Fact | Value | Source |
|---|---|---|
| Construction modification notices, Germany, 2025 | 7,597 | `data/raw/DEU-modif-2025.json` |
| Declared reasons | 5,561 additional works, 1,933 unforeseen circumstances, rest < 60 each | `docs/output/radar.json` |
| Published by Deutsche Bahn group companies | 5,515 (73%) | `docs/output/radar.json` |
| Links to an earlier notice | 7,606 (some modifications link two) | `modification-previous-notice-identifier` |
| …of which a publication number (`NNNNNN-YYYY`) | 5,154 | same |
| …of which a UUID (procedure identifier) | the rest | same |
| Year of the linked notice | 2019: 318 · 2020: 550 · 2021: 884 · 2022: 1,012 · 2023: 1,468 · 2024: 435 · 2025: 163 · older: 324 | same |
| Linked to a 2025 award already downloaded | 97 | `docs/output/radar.json` |
| Winner returned by the search API for pre-eForms notices (before late 2023) | **No**: on a sample of five 2021–2023 notices only notice type and buyer came back | test query, 24 Nov 2026 |
| Linked notice is a contract notice, not an award | 2 of the same 5 | same |
| Value field of a modification | not known whether it is the change or the new contract total | open |

## Steps

Each step ends with a check. Steps 0–7 give a contractor- and buyer-level
analysis of modified contracts; step 8 adds the share of contracts that get
modified, which needs all contracts, not only modified ones.

### 0. Spike on 50 originals (go / no-go)

Take 50 linked publication numbers from 2021–2023, download their XML
(`https://ted.europa.eu/en/notice/{id}/xml`), and check: which schema they
use (TED R2.0.9 forms, e.g. F03 contract award), where the contractor name,
contract value and number of tenders are, and how the modification value
compares with the original value.

*Check:* contractor found in ≥ 90% of the award notices; value semantics
settled. If not, stop and record why.

*Outcome (24 Nov 2026): GO — see [step0-spike.md](step0-spike.md).
Contractor in 34/37 DE awards (92%); the value field mixes change and
stale copy of the total, disambiguated in step 5 by the ratio rule. Links
validate by buyer match (~90% usable).*

### 1. Resolve every link to a notice

- Publication numbers: direct.
- UUIDs: they are the previous notice's eForms notice-id plus a lot suffix;
  strip the suffix and resolve via `notice-identifier = <uuid>`
  (corrected from procedure-identifier in step 0; see step0-spike record).

*Check:* share of modifications resolved, by link type.

*Outcome: 7,590/7,606 resolved (99.8%); 9 UUIDs unresolvable (deleted or
out of window).*

### 2. From contract notice to award

Some links point to the call for tenders, not the award. For eForms, follow
the procedure identifier to the award notice. For older forms, use the
award notice's reference to the earlier publication; where there is none,
report the modification as unattributed rather than guess by title.

*Check:* share of links ending at an award, by year.

*Outcome: 6,562 end at an award; 1,012 land on notices with no award in
corpus (OJ follow, unattributed); 9 XML + 7 eForms originals missing.*

### 3. Download the originals

- eForms (late 2023 onwards): search API, fields `winner-name`,
  `winner-identifier`, `tender-value`, `received-submissions-type-val`.
- Older: one XML per notice, about 4,200 notices; at the TED etiquette of
  1.5 s per request that is under two hours, run in the background, cached
  in `data/raw/xml_de/`.

*Check:* every resolved award has a cached file; failures counted.

*Outcome: 1,088 + 94 cached XML, 8 × 404 placeholders; 576 eForms
originals via API (2025 awards already local). Universe is 1,511 pub links
+ 441 UUIDs, not ~4,200.*

### 4. Parser for the old forms

A tested parser (fixtures from step 0) for the pre-eForms award forms:
contractor name and address, national ID when present, contract value,
number of tenders, lot. Same style as `tender_model.multilot`.

*Check:* tests on fixtures; on the spike sample, parsed values match the
readable notice page.

*Outcome: `tender_model/old_award.py` + `tests/test_old_award.py`
(F03/F06 awards, notices, unsuccessful lots, OJ refs, contracting buyer).*

### 5. Value of a modification

From step 0: decide whether the value is the change or the new total. Then
compute contract growth = change / original value, with placeholders
(0, 0.01) treated as missing.

*Check:* a hand-checked sample of 20 modifications against the readable
pages.

*Outcome: ratio rule confirmed — see [step5-values.md](step5-values.md)
(case 1 exact to the cent). Growth shown only for the delta/new-total
subset; copies carry no price information.*

### 6. German company identity

There is no organisation number as in Sweden. Normalise names (legal forms
GmbH, AG, GmbH & Co. KG; "Niederlassung …" branches; umlauts), group by
normalised name plus postcode, and use the national ID where the notice has
one. Optional: GLEIF (LEI) for large groups.

*Check:* 100 random merges checked by hand; precision reported.

*Outcome: only 29 multi-spelling merges exist; 29/29 correct — see
[step6-identity.md](step6-identity.md). Deviations: head + legal-form
class (not postcode, which fragments branches); ambiguity on normalised
heads.*

### 7. Analysis and outputs

Per contractor and per buyer: modified contracts, modifications per
contract, contract growth, mix of declared reasons. Rates with a
hierarchical gamma–Poisson prior so small contractors are not ranked on two
contracts; intervals shown. Every table with and without Deutsche Bahn
(73% of the data).

Outputs: a contractor table, a buyer table, two example briefs, a page
section replacing the appendix.

*Check:* numbers regenerate from the pipeline; limits stated on the page.

*Outcome: `docs/output/change_orders.json` (720 companies, 181 buyers),
two briefs, page section with contractor/buyer tables. DB share is 79%.
Limits on the page: 34% unattributed contractors, growth only where both
values are real.*

### 8. The heavy part: all contracts, not only modified ones (optional)

Steps 0–7 only see contracts that were modified. To say "contractor X's
contracts are modified more often than average" we need every German
construction award of 2019–2023 with its winner, as the denominator. That
is on the order of 100,000 notices, mostly pre-eForms, so the search API
gives no winner and per-notice XML at 1.5 s would take about 40 hours.

Before doing it that way, check whether TED's bulk downloads of daily
notice packages cover those years: one archive per day instead of one
request per notice would make it feasible.

*Check:* denominator built for at least 2022–2023; share of contracts
modified per contractor, with intervals.

*Status: bulk check done — monthly packages (`ted.europa.eu/packages/monthly/{yyyy-n}`,
anonymous, back to 1993) make it feasible. Not implemented (optional).*

*Outcome (24 Nov 2026): DONE for 2022–2025. 24 monthly packs (~5 GB) →
52,873 German construction awards as denominator for 2022–2023, plus the
2024–2025 search-API corpora → 96,733 awards; 851 modified contracts in
coverage. Share per contractor with Beta-Binomial shrinkage (mean-anchored
prior, 95% intervals) in `change_orders.json` ("modification_share") and
on the page. Giants rank low by share (Leonhard Weiss 22/1,949 = 1.1%
[0.7–1.6%]; STRABAG 11/720 = 1.5%); small rail specialists rank high with
wide intervals (Peter Gross Rail 7/32 = 16.9% [7.3–29.4%]). Recent awards
had less time to accumulate change orders, so shares are lower bounds.
Pack formats vary (flat daily dirs vs nested daily tarballs; 8-digit
zero-padded names normalised to 6; API numbers unpadded — matched
canonically).*

### 9. Finer causes from the text (optional)

The declared codes are coarse (79% "additional works"). The descriptions
(`modification-description`, `modification-reason-description`, German
free text) could be classified into a fixed set of causes (design change,
ground conditions, quantities, client request, schedule, defects). With an
LLM as classifier this needs: the category list written first, a sample of
at least 100 classified by hand, and agreement reported (Cohen's κ). It
needs someone who reads German for the hand sample.

*Check:* κ reported; categories used only if agreement is acceptable.

## Order and decisions

Step 0 decides whether to continue. Steps 1–7 are the core. Step 8 depends on
the bulk-package check. Step 9 depends on having a German reader for the
hand sample and on the cost of the classifier.

## Start here

```bash
uv run python scripts/build_radar.py   # current appendix numbers
```

Then step 0. Raw data already cached: `data/raw/DEU-modif-2025.json`,
`data/raw/DEU-awards-2025.json`.
