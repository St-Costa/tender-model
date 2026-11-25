# Change orders in Germany: plan to finish the analysis

Status: done through step 8, reviewed twice (24 Nov 2026, see
[Review](#review-24-nov-2026) at the end), modifications of 2022–2025. Results in
[results.md §6](../model/results.md); page section in the appendix of
`docs/output/index.html`.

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

*Outcome (after review): 6,833 links end at an award. eForms links are
followed through the procedure (contract notices, 164 resolved) or the
modification chain (earlier modifications, 56 resolved); 738 stay
unattributed (no award in the procedure, several awards, forked chains, 30
modifications citing their own identifier); 9 XML + 10 eForms originals
missing.*

### 3. Download the originals

- eForms (late 2023 onwards): search API, fields `winner-name`,
  `winner-identifier`, `tender-value`, `received-submissions-type-val`.
- Older: one XML per notice, about 4,200 notices; at the TED etiquette of
  1.5 s per request that is under two hours, run in the background, cached
  in `data/raw/xml_de/`.

*Check:* every resolved award has a cached file; failures counted.

*Outcome: 1,192 cached XML (8 × 404 placeholders); eForms originals via
the search API, including the late-2023 notices whose XML is eForms (57
links, previously lost to the old-form parser). Universe is 1,511 pub
links + 441 UUIDs, not ~4,200.*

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
(case 1 exact to the cent), tightened in review: copies within a rounding
tolerance, a 50% cap per modification (§ 132 GWB), one growth figure per
modification. Growth shown only where the amount is stated (791).*

### 6. German company identity

There is no organisation number as in Sweden. Normalise names (legal forms
GmbH, AG, GmbH & Co. KG; "Niederlassung …" branches; umlauts), group by
normalised name plus postcode, and use the national ID where the notice has
one. Optional: GLEIF (LEI) for large groups.

*Check:* 100 random merges checked by hand; precision reported.

*Outcome: 29/29 merges correct at first; the review found splits the
check could not see (address or description after the legal form,
spelled-out Aktiengesellschaft, spellings without a legal form) and fixed
them — see [step6-identity.md](step6-identity.md).*

### 7. Analysis and outputs

Per contractor and per buyer: modified contracts, modifications per
contract, contract growth, mix of declared reasons. Rates with a
hierarchical gamma–Poisson prior so small contractors are not ranked on two
contracts; intervals shown. Every table with and without Deutsche Bahn
(73% of all modifications, 81% of the linked ones).

Outputs: a contractor table, a buyer table, two example briefs, a page
section replacing the appendix.

*Check:* numbers regenerate from the pipeline; limits stated on the page.

*Outcome: `docs/output/change_orders.json` (contractor and buyer tables,
with and without Deutsche Bahn, 81% of usable modifications), two briefs,
page section. The gamma–Poisson shrinkage was dropped in review: its prior
sat at the floor (b = 0.5) and changed nothing; tables rank by number of
changed contracts instead.*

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

*Superseded by the second review (below). First outcome: 83,142 single-firm awards of 2022–2025 (bulk
packs for the old forms, search API for eForms from October 2023); 929
have a change order published in 2025. The buyer dominates: 4.2% of
Deutsche Bahn awards against 0.7% for others. Each firm is compared with the
share its buyer mix predicts, with an exact binomial test and
Benjamini–Hochberg at 5% over the 554 firms with at least 20 awards: one
firm above (EUROPTEN), two below (Leonhard Weiss, Ed. Züblin). Rules in
`tender_model/change_share.py`.*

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

The commands, in order, are in [pipeline.md](../data/pipeline.md) (from
`resolve_change_orders.py` to `build_modification_share.py`). Raw data is
cached under `data/raw/` (modifications, linked originals, bulk packs).
Next step: step 9 (finer causes from the text).

## Review (24 Nov 2026)

A review before merging into the page found these problems; all are fixed,
each with a regression test.

| Problem | Effect | Fix |
|---|---|---|
| Late-2023 originals in eForms read with the old-form parser | 46 awards, ~340 modifications lost | Format decided from the XML, eForms read through the search API |
| 2024+ links to contract notices (85) and earlier modifications (93) taken as awards | No winner, or a change amount used as the contract value | Follow the procedure or the chain to one award, else unattributed |
| Denominator counted eForms winners once per lot, numerator per contract; multi-winner awards on one side only | Shares too low for multi-lot winners | Single-firm award notices on both sides; numerator restricted to the firm's own awards |
| Late-2023 eForms awards missing from the denominator | Coverage gap | `scripts/fetch_deu_awards.py` |
| Ratios above 1.5 read as changes, rounded copies as ~100% changes, field and text growth both counted | Growths up to +351% in medians | 50% legal cap, copy tolerance, one growth per modification |
| Names with an address, branch or description after the legal form; spellings without a legal form | One firm split in several; false "below" verdicts (e.g. Hentschke Bau 0 of 128, while "Hentschke Bau GmbH" had 8 changed contracts) | Name ends at the first legal form; unclassed spelling joins the single classed one |
| Share compared with the overall mean | Firms working for Deutsche Bahn looked "often modified" | Expected share from the firm's buyer mix |
| Verdict from a shrunk interval, no correction for many firms | 36 firms flagged, most by chance (0 of 255 at 0.7% expected is 17% likely) | Exact binomial test, Benjamini–Hochberg |
| Gamma–Poisson prior at its floor | Claimed a correction that did nothing | Dropped; raw ratio shown |
| Page said "share of contracts later modified" | Overstated: only 2025 modifications are in the data | Wording and a limit on the page |

### Second round (24 Nov 2026)

| Problem | Effect | Fix |
|---|---|---|
| `AWARD_FORMS` included F20 (modification) and F15 (transparency notice) | 20,199 modifications counted as 2022–2023 awards, mostly Deutsche Bahn: Leonhard Weiss had 1,830 "contracts" instead of 252, the Deutsche Bahn rate looked like 4% instead of 34%, and both firms "below" their buyers were artefacts | Awards are F03/F06 only; a pipeline check stops on any other form |
| Only 2025 modifications in the data | Shares were lower bounds, contracts changed in other years counted as unchanged | Modifications of 2022–2025: eForms from the search API, F20 from the bulk packs (which name the contractor and the totals before and after; the F20 contractor agrees with the award in 89% of cases where both are known, the rest mostly a consortium against one member) |
| Additional-works tag read in one spelling only | 15,857 F20 causes "unknown" | Both spellings |
| Expected share from two buyer groups only | Firms working for buyers that publish more looked unusual | Expected from each buyer's other contracts, the firm's own left out |
| Test assumed independent contracts | Clustered lots and call-offs could look like a firm effect | Quasi-binomial with the dispersion estimated from the firms |
| Three definitions of Deutsche Bahn in three scripts | Tables and expectations split differently | `tender_model.de_buyers` |
| Figures typed in docs drifted three times | Readers see stale numbers | `tests/test_docs_numbers.py`; pipeline checks in `tender_model.change_checks` |

Result: no firm differs from what its buyers predict, under the main
specification and three alternatives (`sensitivity` in the output). The
buyer effect is large and stable by award year.

### Third round (24 Nov 2026)

| Check | Finding | Action |
|---|---|---|
| Headline rate against awards without a published winner | 20% of Deutsche Bahn awards publish no winner and are modified less often (13.7% against 35.6%); leaving them out inflated the Deutsche Bahn rate | Buyer-group rates and the year table use every award; the firm comparison keeps single-firm awards |
| 38 change orders per contract for Leonhard Weiss | Real: single large Deutsche Bahn contracts (VDE 8.1, Stuttgart 21, RRX) with up to 249 distinct F20 notices each, no duplicates | Concentration reported: the tenth of changed contracts with the most carry about two thirds of all change orders |
| Hand check of new links (F20 and 2024), 11 random cases against TED pages | 11/11: contractor on the award page, modification cites that contract | None |
| Every generated sentence reread | Placeholders taken as firms ("siehe Punkt V.2.3", contract numbers in the name field); briefs said "2025"; buyer names lower-cased | `is_placeholder_name`; briefs and tables generated from the data |

## Leads (25 Nov 2026)

Since the buyer alone forecasts change orders, the appendix ends in a call
list for Germany (`tender_model.change_leads`): each buyer's rate is the
share of its mature contracts (first two award years) with a change order;
a contractor's expected change orders are the sum of those rates over its
open contracts (last two award years, still running at the latest award
decision in the data: a finished contract gets no more change orders).
Listed under each lead: contracts with a buyer changing 20%+ of its
contracts first, newest award first, with award and end dates (the start date can be a planned date months ahead). Hot: change orders already
published in the latest year and at least one expected on open contracts;
warm: one of the two. Figures in `leads` of `docs/output/change_orders.json`;
the page section is `scripts/page_change_orders.py` (three hot and three
warm leads).

