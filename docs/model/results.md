# Results

Every number here is read from a generated file: `data/raw/build_summary.json`,
`docs/model/validation.json`, `crowding.json`, `forward_test.json`,
`hierarchical.json`, `europe.json` and `docs/output/accounts.json`. Rerun the
pipeline ([pipeline.md](../data/pipeline.md)) to reproduce them.

## In one paragraph

Once the bidders on a Swedish public construction tender are known, the
winner is close to a draw among them: a model of firm strength does not beat
"1 in n", and firms that beat the odds one year do not the next. What a firm
can see coming is how many bidders a tender will attract, and that can be
forecast on the day it is published (a test fixed in advance, passed). Across
seven EU countries, more bidders push the winning bid further below the
buyer's estimate, as an auction model predicts. The practical rule that
follows is simple enough to explain on a call: a bid in a tender with six or
more bidders is a long shot, and 37% of all bids are long shots.

## Data

| | |
|---|---|
| Swedish award notices, 2023 to 23 Nov 2026 | 5,129 |
| Usable tenders (all bidders known, one winner among them) | 1,508: 1,153 single-lot + 355 lots recovered from the XML of multi-lot notices |
| By year | 2024: 350 · 2025: 577 · 2026: 581 · 2023: 0 (pre-eForms schema) |
| Bids · companies | 6,253 · 1,320 (from 1,418 spellings, merged by organisation number) |
| Swedish award notices for the crowding model | 2,379 single-lot notices with the number of tenders received |
| Europe 2025, notices with winning bid and estimate | 4,067 in seven countries, 3,652 after the data rule below |

Filters and identity rules: [pipeline.md](../data/pipeline.md). The recovered
lots lean towards smaller lots with one distinguishable winner.

## 1. Who wins: firm strength does not predict

**Set-up.** Conditional logit, P(i wins) = exp(θᵢₐ) / Σⱼ exp(θⱼₐ), with
θᵢₐ = θᵢ + β·xᵢₐ: firm strength θᵢ with a Normal(0, 0.5) prior, plus four
features that vary between bidders of the same tender (work-type fit, NUTS
distance from the firm's usual region, earlier bids with the same buyer,
size of the opponents). Fit on 2024, temperature on 2025, test on 2026
(581 tenders, 734 firms, most of them seen rarely or never in 2024).

| Predictor (2026) | Log-loss | Brier |
|---|---:|---:|
| 1 in n | **1.284** | **0.695** |
| Historical win rate | 1.375 | 0.735 |
| Firm strength | 1.302 | 0.707 |
| Firm strength + features | 1.359 | 0.736 |
| Same, temperature fitted on 2025 | 1.289 | 0.699 |

The best version is indistinguishable from 1 in n: difference +0.005, 95%
paired bootstrap interval [−0.006, +0.015]. Without recalibration the model
is worse than 1 in n (+0.075 [+0.040, +0.109]): it is overconfident, and a
temperature of 3.3 is needed to undo that. More shrinkage always helps
(prior variance 0.25 → 2.0: log-loss 1.341 → 1.438), which is what happens
when strengths carry no signal.

**Persistence.** For the 63 firms with at least five bids in both 2025 and
2026, the standardised surplus of wins over 1 in n correlates 0.12 between
the two years (95% interval [−0.17, 0.39]). Within a year firms do differ a
little more than chance (variance of the surplus 1.38 in 2025, 1.25 in
2026, against 1 for a pure draw); the differences do not carry over.

**Hierarchical fit (descriptive).** NumPyro, non-centred, four chains of 500
draws on all 1,508 tenders: spread of strengths τ = 1.13 (90% interval
0.97–1.29); split R-hat ≤ 1.005, effective sample size ≥ 387. Firms do look
different in hindsight. Two caveats: lots of one notice share bidders and
are not independent, which widens τ; and hindsight spread is exactly what
the persistence test says does not predict.

**Specification history.** Features tried and dropped: firm size and size
fit (wrong sign, collinear), and "Trafikverket × non-price criterion", which
takes the same value for every bidder of a tender, so it cancels in the
softmax and is not identified. An earlier NumPyro version had a tender-level
random effect with the same problem; it was removed.

**Caveat on the test set.** The 2026 set was used several times while the
model was developed (two specifications, the prior grid, the temperature).
Read this as a robust null, not a single clean test. The clean test is the
forward test below.

## 2. How crowded a tender will be: predictable

Pre-registered in [preregistration.md](preregistration.md) before it was run
(Test 1). Negative binomial regression of the number of tenders received on
fields known at publication: log estimated value (with a missing flag), price
only, open procedure, framework agreement, Stockholm, work type.

| 2026, 1,020 tenders (fit on 1,359 from 2024–2025) | Model | Average only |
|---|---:|---:|
| Mean log score | −2.382 | −2.444 |
| Mean absolute error, bidders | 2.33 | 2.49 |
| Brier score, six or more bidders | 0.182 | 0.198 |

Difference in log score +0.061, 95% interval [0.026, 0.094]: **passes.**
Calibrated by decile: predicted 2.5 → observed 3.0 in the least crowded
tenth, 6.9 → 7.6 in the most crowded. Effects (log scale): open procedure
+0.32, framework agreement +0.32, missing estimate +0.52, engineering
structures −0.47 against other work, price-only criterion −0.07.

The effect is modest but it is the only forecastable part of the win
chance, since E[1/n] is the ex-ante chance of winning.

## 3. Forward test of the win model

Specifications A (no firm strength, buyer history only) and B (the model
above) are frozen in `forward_test.json` and scored on usable awards
published after 23 Nov 2026 against 1 in n. First reading at 150 tenders,
decision at 300 (about seven months). Status: waiting.

## 4. The long-shot rule and the account list

A bid pays if p·M > c (win chance × margin > bid cost, both as a share of
contract value). With p ≈ 1/n that becomes n < M/c: fewer than six bidders
at the base scenario (c = 0.6%, M = 3%; sources in
[thresholds.md](thresholds.md)), eleven at the optimistic one, three at the
conservative one.

- 301 of 1,508 tenders had six or more bidders; they drew 2,287 of 6,253
  bids (37%).
- Expected cost of those bids beyond their expected margin, all bidders
  together: 790 MSEK at the base scenario (35 MSEK optimistic, 5,479 MSEK
  conservative). The range is the honest answer: the rule is robust, the
  size depends on bid cost and margin.
- Account list: firms with at least five long shots, ranked by that cost;
  regional and mid-size firms apart from national groups. Each has a brief.
  These are descriptive facts about past bids, not predictions.

## 5. Europe: more bidders, lower winning bids

With Gumbel bid noise of scale s, the winning log bid sits s·(ln n + γ)
below consensus cost, so log(winner / estimate) falls linearly in ln n with
slope −s; buyers' optimism only moves the intercept.

**Data rule.** An estimate exactly equal to the winning bid is the contract
value copied after the award (43% of Dutch, 27% of Swedish, 12% of French
rows): 415 notices excluded. This rule was added after seeing a Dutch slope
of exactly 0; with those rows kept the main slope is −0.150 instead of
−0.165.

| Estimator (3,652 notices, 7 countries) | Slope | 95% interval |
|---|---:|---|
| Median regression, one intercept per country (primary) | −0.165 | [−0.187, −0.144] |
| OLS, one intercept per country | −0.211 | [−0.283, −0.139] |
| OLS, one pooled intercept | −0.081 | [−0.151, −0.011] |

Median regression is primary because log(winner / estimate) has heavy
tails: 5% of notices have a winning bid below an eighth of the estimate.
Median winning bid against estimate: −12% with two bidders, −14% with
three, −16% with 4–5, −20% with 6–8, −27% with 9–15, −36% with 16 or more.
About 11% lower per doubling of bidders.

| Country | Notices | Median slope [95%] | s from bid range |
|---|---:|---|---:|
| Germany | 2,074 | −0.18 [−0.21, −0.16] | 0.12 |
| France | 542 | −0.48 [−0.78, −0.16] | – |
| Spain | 477 | −0.05 [−0.10, −0.02] | 0.05 |
| Sweden | 344 | −0.12 [−0.31, +0.08] | 0.11 |
| Poland | 97 | −0.03 [−0.27, +0.16] | 0.10 |
| Netherlands | 91 | −0.31 [−0.43, +0.11] | 0.08 |
| Belgium | 27 | too few | 0.07 |

**Two measures of s.** From the bid range (highest − lowest over d₂(n),
converted to the Gumbel scale) s is 0.05–0.12 by country; from the slope it
is 0.17. Same order of magnitude, but the slope is steeper than the bid
spreads imply: part of the fall is probably in the estimates (for example,
generous estimates on tenders that attract many bidders). The model gets
the direction and the log shape; it does not account for the whole size.

## 6. Change orders in Germany (appendix)

Figures from `docs/output/change_orders.json`; `tests/test_docs_numbers.py`
fails if this section drifts from it.

45,797 construction contract modifications published in 2022–2026 (10,548,
11,471, 9,563, 7,597 and 6,618 by year), each with the buyer's declared
reason; Deutsche Bahn group companies publish 34,302. Linked to the contract
they change ([change-orders/plan.md](../change-orders/plan.md)): 39,375
reach the original award (4,787 contracts); 12,114 are on awards with
several firms or no published winner and are not attributed to a firm.
1,926 of the changed contracts have a single change order. Where the amount
can be read (10,199 modifications), the median change adds 0.9% to the
contract value.

**The buyer, not the contractor, decides how often a contract is seen to
change.** Of 103,720 construction awards of 2022–2026 (with or without a
published winner), Deutsche Bahn's have a published change order in 31.5%
of cases (928 of 2,950), other buyers' in 1.8% (1,768 of 100,770). By award
year, Deutsche Bahn 197 of 425 (2022), 214 of 483 (2023), 256 of 656
(2024), 222 of 732 (2025), 39 of 654 (2026); other buyers 492 of 18,597,
389 of 20,079, 438 of 20,139, 340 of 22,333, 109 of 19,622. Recent
contracts had less time. Change orders are concentrated: the tenth of
changed contracts with the most carry 67.2% of them, and 90.2% of those
contracts are Deutsche Bahn's.

For firms, only the 88,570 awards won by a single named firm can be used.
Each firm is compared with the share its own buyers predict (each buyer's
rate from its other contracts, the firm's own left out), with a
quasi-binomial test and Benjamini–Hochberg at 5% over the 617 firms with at
least 20 awards: **no firm differs from its buyers**. The same holds with
the Deutsche Bahn / other split only, with a threshold of 10 awards (1,830
firms), and without leaving the firm out. An earlier version named three
firms; all three came from errors since fixed (Review in the plan).

Since the buyer alone forecasts change orders, the page lists German
contractors with change orders arriving and expected on their open
contracts (`leads` in the output).

Limits: buyers decide whether to publish a modification at all; recent
contracts had less time to be modified; firms are matched by name.

## What this means for a sales team

- **Who:** firms that habitually bid on crowded tenders spend most on bids
  they are unlikely to win, and that is visible in public data.
- **Why:** the brief shows it in their own tenders, by number of bidders.
- **When:** the week a crowded tender is published in their region and line
  of work.
- **What not to claim:** that a firm is "weak" or "strong". The data does
  not support predicting that.
