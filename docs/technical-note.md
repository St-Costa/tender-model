# Technical note: who wins public construction tenders, and what it means for whom to call

## Question

Construction firms spend a share of every contract's value preparing bids
they mostly lose. Which firms spend most on bids they were unlikely to win,
and when is the right moment to talk to them? The answer should come from
public data and survive an out-of-sample test.

## Data

TED, the EU procurement journal, via its public search API and the full
eForms XML. Of seven countries checked, only Sweden routinely lists every
bidder (72% of construction award notices, 8% or less elsewhere). From
5,129 Swedish award notices (2023 to 23 Nov 2026): 1,508 usable tenders,
6,253 bids, 1,320 companies after merging 1,418 spellings by organisation
number. Multi-lot notices are split per lot from the XML. Europe: 2025
awards in seven countries. Pipeline and filters:
[pipeline.md](data/pipeline.md); pitfalls found on the way:
[ted.md](data/ted.md#pitfalls).

## Model

A first-price auction with Gumbel bid noise of scale s. Read through
McFadden's random-utility result it gives a conditional logit for who wins,
with strength = cost advantage / s. Read through order statistics it
predicts that the winning bid falls below the estimate linearly in ln n with
slope −s. Firm strengths get a hierarchical prior (NumPyro, NUTS). Full
derivation: [model/README.md](model/README.md).

## Findings

1. **Who wins is close to 1 in n.** On 581 tenders from 2026 the best
   version of the model is indistinguishable from 1 in n (log-loss
   difference +0.005, 95% interval [−0.006, +0.015]). Firms' win surplus
   does not persist from 2025 to 2026 (correlation 0.12 over 63 firms,
   interval [−0.17, 0.39]). In hindsight firms look different (τ = 1.13);
   that difference does not predict.
2. **Crowding is predictable.** A negative binomial model of the number of
   bidders, specified and committed before it was run, beats the average on
   1,020 tenders from 2026: +0.061 log score per tender, interval
   [0.026, 0.094]; least crowded tenth 3.0 bidders, most crowded 7.6.
3. **More bidders, lower winning bids.** Across seven countries the median
   winning bid falls from −12% of the estimate with two bidders to −36%
   with sixteen or more; slope −0.165 [−0.187, −0.144]. Clear in Germany,
   France and Spain. The slope is steeper than bid ranges alone imply
   (s 0.17 vs 0.05–0.12): the model gets the shape, not the whole size.

## From findings to a rule

If p ≈ 1/n, bidding pays when n < M/c. With a bid cost of 0.6% and a margin
of 3% (sourced in [thresholds.md](model/thresholds.md)) that is fewer than
six bidders. 37% of Swedish bids go to tenders with six or more. Their cost
beyond the expected margin is 790 MSEK over the period at the base
scenario, 35 MSEK to 5.5 BSEK across scenarios: the rule is robust, the
size depends on assumptions, and the page shows all three.

## Outputs

- **Lead classification (part 1 of the page):** Swedish contractors classed
  Hot, Warm or Cold for this week's tenders, from the 1/n rule, the crowding
  forecast and each firm's chance of bidding; part 2 shows how the list was
  built.
- **Account list and briefs:** firms with at least five long shots, ranked
  by their cost; national groups apart. Each brief shows the firm's own
  tenders by number of bidders, frequent buyers and competitors, recent
  long shots with links.
- **Weekly signal:** new Swedish construction tenders with expected
  bidders, chance of six or more, and who usually bids for that buyer and
  that work in that region. Every forecast is stored to be scored later.
- **Europe:** chart and table by country.
- **Change orders (part 3):** German change orders traced to the contract
  they change: contractors and buyers, the share of each firm's contracts
  modified against the share its buyers predict, and the leads that follow
  ([change-orders/plan.md](change-orders/plan.md)).
- **Tender corrections (part 4):** German tenders corrected by the buyer
  while bidding is open, what the corrections change, and the leads that
  follow ([corrections/README.md](corrections/README.md)).

One static page ([output/index.html](output/index.html)) rebuilt from the
pipeline; no number is typed by hand.

## How the analysis was kept honest

- Two tests written down and committed before being run
  ([preregistration.md](model/preregistration.md)); the forward test of the
  win model runs on awards that did not exist at the freeze.
- The reused 2026 test set is declared as reused.
- Choices made after seeing data are labelled as such, with the
  alternative reported (the copied-estimate rule in Europe).
- Two non-identified terms (a tender-level feature and a tender-level
  random effect) were found and removed; both cancel in the softmax.

## Limits

Only tenders above the EU threshold; losing prices redacted in Sweden;
company status as of Bolagsverket's weekly file; costs depend on bid cost and margin;
nothing here measures whether a firm would buy software.

## Next

Score the forward test and the stored crowding forecasts as awards arrive;
classify the free-text causes of German change orders.
