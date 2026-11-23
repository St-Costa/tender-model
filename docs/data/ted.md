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

- **Sweden: complete participation.** Every bidder is listed with its organisation number (88%) and the place of performance (100%). Win probability can be modelled on who actually competed, not guessed. About 570 usable tenders per year, ~2,000 over 2023-2026.
- **Rest of Europe (BE, ES, DE; NL and PL thinner): bid count + lowest and highest bid + estimate.** Enough to estimate bid dispersion per segment.
- **Germany: contract modifications are public.** 7,597 works modifications in 2025 (ES 626, BE 72, SE 1). On a 250-notice sample, description, reason, justification (79% `add-wss` additional works, 19% `mod-cir` unforeseen circumstances), value and link to the original award are all 100% filled.

## Pitfalls

- **Arrays are per notice, not aligned per lot.** About 15% of notices have several lots: use the XML for those, or restrict to single-lot notices first.
- Text fields are dicts keyed by language (`{"swe": [...]}`).
- **Losing bid prices are not usable.** The Swedish XML has one `LotTender` per bid, but losing amounts are 0 (redacted).
- **Framework agreements** have several winners and an estimate equal to the framework ceiling. Exclude them (`framework-agreement-lot` ≠ `none`) from the bid-win model.
- **Modification notices have no winner.** Follow `modification-previous-notice-identifier` to the original award to get the contractor. Some values are placeholders (0.01): filter them.
- Cross-border winners are rare by registered country (16-28 per country per year): foreign groups bid through local subsidiaries. Group structure needs an external source (for example GLEIF).

## Usable tender (Swedish bid-win model)

Single lot; not a framework agreement; number of tenderer names = number of tenders ± 1; exactly one winner, and the winner is among the tenderers; at least 2 tenderers. 2025: 460 tenders, 662 companies.

## Company identity

- Key: organisation number (`organisation-identifier-tenderer`, `winner-identifier`, format `556xxx-xxxx`). Fallback: normalised name (lower case, strip "AB", "Aktiebolag", "(publ)", collapse spaces).
- Companies of the same group (Peab Sverige, Peab Anläggning, Peab Asfalt) stay separate in the model because they compete differently, and are grouped in the account list.
- Before listing a company, check that it is not bankrupt or in reorganisation (source to be chosen).

## Reference numbers (to check nothing broke)

- Winning / estimated value vs n bidders, 7 countries, 1,315 tenders: median 0.99 (n = 2), 0.98 (3), 0.91 (4-5), 0.81 (6-8), 0.80 (9-15), 0.76 (> 15). Least-squares slope on ln(n) ≈ −0.10 (ES −0.06, SE −0.09, NL −0.11, DE −0.15, PL −0.16).
- Bid dispersion from the range, σ̂/μ median: BE 8.5%, ES 6.3%, NL 11.6%, PL 12.8%, SE 15.0%, DE 15.9%.
- Sweden 2025: 3.8 bidders per tender on average, average win rate 29%. Variance of standardised win surplus vs "1 in n" = 1.73 (1 would mean no difference between firms).
- Peab Anläggning 2025: 63 bids, 11 wins, 19.2 expected under "1 in n".
