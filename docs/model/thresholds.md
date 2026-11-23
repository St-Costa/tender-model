# Bid/no-bid threshold: sourced ranges for c and M

Decision rule (layer 5): bid iff `p * M > c`, i.e. `p > c/M`, where
**c** = marginal cost of preparing one bid (% of contract value) and
**M** = expected operating margin on contract value if won (%),
before deducting bid costs.

The old example (`c = 0.5%`, `M = 5%`, `p* = 10%`) is kept only as the
optimistic corner. Base planning now uses the sourced scenarios below.
Every account figure is shown with a sensitivity table, not a single ratio.

## Bid preparation cost (c)

| # | Source | Value | Year | Country | Reliability |
|---|---|---|---|---|---|
| 1 | Constructing Excellence / MarketingWorks + Univ. of Reading bid-cost survey (n=179 firms, £8bn costed bids) | mean **0.57%** of project value (losers 0.48%, winners 0.65%) | 2014 fieldwork | UK | high |
| 2 | Univ. of Reading EPSRC programme (Hughes, Hillebrandt, Greenwood) | contractors **0.5–3%** of turnover on tendering; main contractors ≈2.5% selling | 2001–2012 | UK | high (wide range = definition scope) |
| 3 | Chalmers ECI thesis, interviews with Swedish contractor managers | fixed-price tender **0.5–1.0%, mean ≈0.8%**; civil works 0.7–1.0% | 2015 | **Sweden** | medium-high (only SE-specific c found, small-n) |
| 4 | CRC Construction Innovation (Dalrymple et al.) | **≈0.5%** per bidder construct-only with BoQ; **≈3%** per bidder design-and-construct | 2006 | Australia | medium (expert estimate) |
| 5 | Idiro / CIF public-tendering survey | contractors spend **≈1%** of project value; mean success 1 in 5 | 2022 | Ireland | medium |

Where to find them, and whether the figure was re-checked against the
source on 23 Nov 2026:

- 1: [Constructing Excellence, bid cost survey](https://constructingexcellence.org.uk/4015-2/):
  0.57% overall, 0.65% winners, 0.48% losers, **checked**. The survey year
  is given as 2014 there and 2006 in a
  [University of Reading paper](https://centaur.reading.ac.uk/105980/9/204-6281-1-PB.pdf);
  to be settled before citing a year.
- 2: [Reading REF impact case study](https://impact.ref.ac.uk/casestudies/CaseStudy.aspx?Id=42960)
  and [Hughes, Hillebrandt, Lingard and Greenwood (2001)](https://centaur.reading.ac.uk/4305):
  not re-checked.
- 3: [Hill, *Decision-Making by Contractors in Large Infrastructure Tenders*, Chalmers](https://odr.chalmers.se/handle/20.500.12380/244305):
  document located, figure not re-checked.
- 4: CRC Construction Innovation report: not re-checked.
- 5: [CIF, *Public Tendering Practices and their Impact on Delivering Value*](https://cif.ie/?p=47898):
  report located, the 1% figure not re-checked.
- 6: [Veidekke Byggmarknadsbarometer, March 2025](https://veidekke.com/contentassets/ca5327a305084021a43dcdae1730a2f4/veidekkes-byggmarknadsbarometer-mars-2025.pdf)
  (profitability section): not re-checked.

The base scenario rests on source 1 (checked) for c and on the contracting
segment margins for M; the conservative and optimistic scenarios exist
because the other sources are not all checked.

## Operating margin (M) — contracting segments, not group/EBITDA

Eurostat SBS gross operating surplus (≈EBITDA, pre-depreciation, incl.
micro-firm mixed income) is **not** M and is never plugged into `p > c/M`.

| # | Source | Value | Year | Country | Reliability |
|---|---|---|---|---|---|
| 6 | Veidekke Byggmarknadsbarometer (SCB data) | median operating margin **2–3%** (10y, 200+ employees); group EBIT 2024: Peab 5.2%, Skanska 3.8%, NCC 3.3%, Veidekke 3.9% | 2025, data 2013–24 | Sweden | high |
| 7 | Skanska / Peab / NCC segment reports FY2024 | Skanska Construction 3.5%; Peab Construction 1.7%, Civil 3.0%; NCC Building Sweden 0.2% (trough, SEK 250m provision), Nordics 3.1% | 2024 | Sweden/Nordics | high (audited; use contracting segments) |
| 8 | SCB Företagens ekonomi via AI Auditor / Oxceed | median operating margin **3.8%** (SNI-41, n=13,804, 2024); Oxceed panel 4.7% (2023) | 2023–24 | Sweden | medium (SME mix) |
| 10 | Scope Ratings, large EU contractors | mean EBITDA ≈**4%** (2018–21) → EBIT ≈2–4% after depreciation | 2022 | Europe | medium-high |

## Scenarios used in code and briefs

| Scenario | c | M | p* = c/M | Rationale |
|---|---|---|---|---|
| Conservative (complex / trough margin) | 1.0% | 2% | **50%** | Chalmers upper end; Veidekke lower end |
| Base (standard main-contract bid) | 0.6% | 3% | **20%** | UK 0.57% + Chalmers 0.5–0.8%; Peab-Civil / NCC-Nordics / Skanska ≈3–3.5% |
| Optimistic (simple / good year) | 0.4% | 4% | **10%** | below-mean bid cost; SME-median / good-year EBIT |

Sensitivity grid (p*):

| c \ M | 2% | 3% | 4% | 5% |
|---|---|---|---|---|
| 0.4% | 20% | 13% | 10% | 8% |
| 0.6% | 30% | 20% | 15% | 12% |
| 0.8% | 40% | 27% | 20% | 16% |
| 1.0% | 50% | 33% | 25% | 20% |

Note: base `p* = 20%` coincides with the 1-in-5 win rate in the Irish
survey — a selective-but-plausible bidder breaks even at base assumptions.
