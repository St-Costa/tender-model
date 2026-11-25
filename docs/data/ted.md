# TED data: what exists and how to use it

Verified on 23 Nov 2026 against the live API. Feasibility scripts: [scripts/exploration/](../../scripts/exploration/).

## API

- `POST https://api.ted.europa.eu/v3/notices/search`, free, no key.
- Body: `{"query": ..., "fields": [...], "limit": 250, "paginationMode": "ITERATION", "iterationNextToken": ...}` (max 250 per page).
- Valid field names: send an unknown field and the error lists all 1,830 accepted names (saved in [ted-api-fields.txt](../../scripts/exploration/ted-api-fields.txt)).
- **Rate limit:** parallel requests get HTTP 429. Sequential requests with a 1.5 s pause plus exponential backoff download 2,500 notices in a couple of minutes.
- Structured fields exist only for **eForms** notices (late 2023 onwards). Older notices use a different schema: out of scope.
- Full XML of a notice: `https://ted.europa.eu/en/notice/{publication-number}/xml` (eForms: `efac:LotTender`, `efac:LotResult`, `efac:TenderingParty`).

Queries used (expert syntax, ISO 3-letter country codes):

```text
# contract award notices, construction works
classification-cpv=45* AND notice-type in (can-standard, can-social, can-desg)
  AND buyer-country=SWE AND publication-date>=20250101 AND publication-date<=20251231

# contract modification notices (change orders)
classification-cpv=45* AND notice-type=can-modif AND buyer-country=DEU AND ...
```

## Useful fields

| What | API field | eForms term |
|---|---|---|
| Number of tenders received | `received-submissions-type-val`, read where `received-submissions-type-code` = `tenders` | BT-759 / BT-760 |
| Winning tender value | `tender-value` | BT-720 |
| Lowest / highest tender received | `tender-value-lowest` / `tender-value-highest` | BT-710 / BT-711 |
| Estimated value | `estimated-value-lot`, `estimated-value-proc` | BT-27 |
| Winner | `winner-name`, `winner-identifier`, `winner-size`, `winner-country` | |
| **All tenderers** | `organisation-name-tenderer`, `organisation-identifier-tenderer` | |
| Place of performance (NUTS 3) | `place-of-performance` | |
| Other | `classification-cpv`, `procedure-type`, `award-criterion-type-lot` (price / quality / cost), `framework-agreement-lot`, `buyer-name`, `result-lot-identifier` | |
| Modifications | `modification-description`, `modification-reason-description`, `modification-justification`, `modification-previous-notice-identifier` | |

## Coverage (2025, construction works, award notices)

Volumes: SE 1,265 · BE 596 · NL 880 · PL 2,519 · ES 1,745 · FR 5,588 · DE 23,065 · **UK 10** (the UK left TED in 2021 and uses Find a Tender). Sweden per year: 2023 1,457 · 2024 1,231 · 2026 (to 23 Nov) 1,176.

Share of notices with the field filled (DE and FR on a 2,500-notice sample):

| Country | Notices | N. tenders | Estimated value | Winning value | Lowest + highest | Winner name + id | **All tenderers** |
|---|---|---|---|---|---|---|---|
| SE | 1,265 | 90% | 99% | 51% | 8% | 86% | **72%** (matches the tender count in 92% of cases) |
| BE | 596 | 79% | 11% | 83% | **80%** | 85% | 7% |
| NL | 880 | 85% | 56% | 67% | 15% | 89% | 3% |
| PL | 2,500 | 19% | 31% | 86% | 30% | 86% | 8% |
| ES | 1,745 | 88% | 52% | 93% | **51%** | 93% | 4% |
| FR | 2,500 | 49% | 26% | 85% | 3% | 95% | 1% |
| DE | 2,500 | 71% | 18% | 52% | 21% | 89% | 1% |

**What this enables:**

- **Sweden: complete participation.** Every bidder is listed with its organisation number (88%) and the place of performance (100%). Win probability can be modelled on who actually competed, not guessed. 1,508 usable tenders from 2024 to 23 Nov 2026 (2023 notices predate eForms).
- **Rest of Europe (BE, ES, DE; NL and PL thinner): bid count + lowest and highest bid + estimate.** Enough to estimate bid dispersion per segment.
- **Germany: contract modifications are public.** 7,597 works modifications in 2025 (ES 626, BE 72, SE 1). On a 250-notice sample, description, reason, justification (79% `add-wss` additional works, 19% `mod-cir` unforeseen circumstances), value and link to the original award are all 100% filled.

## Pitfalls

- **Arrays are per notice, not aligned per lot.** About 15% of notices have several lots: per-lot bidders come from the XML ([pipeline.md](pipeline.md)).
- Text fields are dicts keyed by language (`{"swe": [...]}`); names can carry HTML entities (`&amp;`).
- **eForms starts in late October 2023, not in 2024.** A 2023 publication number can be an eForms notice: decide the format from the XML, not the year. The search API returns winners only for eForms notices.
- **A modification's "previous notice" is not always the award.** It can be the contract notice (follow `procedure-identifier` to the award), an earlier modification (follow its own link), a placeholder (`000000-2024`), or the modification itself (its own identifier). See `tender_model.eforms_original`.
- **eForms lists the winner once per lot.** Count a firm once per notice.
- **Form F20 is a modification, not an award.** Bulk packs file it next to F03/F06; counted as an award it adds every modification to the denominator (20,199 in Germany 2022-2023). F15 is an ex-ante transparency notice, not an award either.
- **Old-form modifications (F20) have no link in the search API.** Read them from the bulk packs: `REF_NOTICE` gives the modified contract's notice (the OJ number ends with the publication number), the contractors and the totals before and after are in the notice. The additional-works tag is spelled `ADDITIONAL_NEED` (some schemas `ADDITIONNAL_NEED`).
- **Losing bid prices are not usable.** The Swedish XML has one `LotTender` per bid, but losing amounts are 0 (redacted).
- **Framework agreements** have several winners and an estimate equal to the framework ceiling. Excluded from the bid-win model; kept, with a flag, in the crowding model.
- **An "estimate" equal to the winning bid is not an estimate.** In 43% of Dutch and 27% of Swedish award notices with both values, the estimated value is exactly the winning value: the contract value copied after the award. Excluded from the winner's-discount analysis (it would pull every slope to zero).
- **Heavy tails in winner / estimate.** 5% of notices have a winning bid below an eighth of the estimate (estimates in another unit, framework ceilings). Medians and median regression, not means and OLS.
- **The search matches secondary CPV codes.** `classification-cpv=45*` returns notices whose main code is furniture or event services if a secondary code is construction. Filter on the first code where it matters.
- **Competition notices carry fewer fields in search.** Award criteria are filled in 25% of Swedish construction competition notices in the search API (87% in award notices).
- **Modification notices have no winner.** Follow `modification-previous-notice-identifier` to the original award to get the contractor. Their value field is sometimes the change, sometimes a stale copy of the contract total, rarely the new total; rules in [change-orders/step5-values.md](../change-orders/step5-values.md).
- Cross-border winners are rare by registered country (16-28 per country per year): foreign groups bid through local subsidiaries. Group structure needs an external source (for example GLEIF).

## Usable tender (Swedish bid-win model)

Not a framework agreement; exactly one winner, and the winner is among the tenderers; at least 2 tenderers; number of tenderer names = number of tenders ± 1. Single-lot notices from the API fields, multi-lot notices per lot from the XML. 2024 to 23 Nov 2026: 1,508 tenders (350 / 577 / 581 by year; 2023 has none, its notices predate eForms), 6,253 bids, 1,320 companies.

## Company identity

Organisation number first (canonical `NNNNNN-NNNN`), normalised name as fallback; every spelling sharing a number is one company. Rules and examples in [pipeline.md](pipeline.md#company-identity).

## Reference numbers (to check nothing broke)

Generated, not typed: rerun the pipeline and compare.

- Swedish usable tenders 1,508; bids 6,253; companies 1,320 (`data/raw/build_summary.json`).
- Sweden: 37% of bids go to tenders with six or more bidders (`docs/output/accounts.json`).
- Crowding test on 2026: log-score difference +0.061, 95% interval [0.026, 0.094] (`docs/model/crowding.json`).
- Bid-win model vs 1 in n on 2026: +0.005 log-loss, 95% interval [−0.006, +0.015] (`docs/model/validation.json`).
- Europe: winner's-discount slope and dispersion by country in `docs/model/europe.json`.
