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

### Test 3: richer models do not beat it

Pre-registered before running (Test 3 in
[preregistration.md](preregistration.md)); same split as Test 1. Output:
`crowding_candidates.json`.

| 2026, 1,020 tenders | Log score | vs Test 1 model [95%] | Mean abs. error | Brier, 6+ |
|---|---:|---|---:|---:|
| C0, Test 1 model (negative binomial) | −2.382 | | 2.33 | 0.182 |
| C1, Poisson, same fields | −2.578 | −0.195 [−0.297, −0.112] | 2.33 | 0.187 |
| C2, + buyer's past crowding, NUTS 2 region, finer CPV | −2.382 | +0.001 [−0.024, +0.025] | 2.34 | 0.181 |

Neither qualifies, so the Test 1 model stays and there is no forward
stage. Poisson puts the mean in the same place but is too sure of it: real
counts spread more than a Poisson allows. The richer model explains more
of the spread on 2024–2025 (dispersion 0.22 → 0.17; a buyer's past crowding
is its strongest predictor there) and none of it on 2026.

**How much better any model could do.** With the Test 1 model's mean for
each 2026 tender, an oracle that knew the true mean would have an average
error of 2.37 bidders if the leftover spread were noise at the fitted
dispersion, and 1.69 if all of it were predictable (Poisson). The model is
at 2.33, the average alone at 2.49. So the room is at most about 0.6
bidders per tender, and only if the extra spread comes from something
knowable on publication day; the fields tried here did not find it.
Season and contract duration were not tried: the cached TED fields hold
neither.

## 2b. Who will bid on a new tender: predictable (added later, not pre-registered)

For each tender, every company with at least one earlier bid is a candidate;
it either bid or did not (all bidders are published). The chance that a
company bids is the observed bid rate of company–tender pairs with the same
number of earlier bids for the buyer and on the same work type in the same
NUTS 2 region (`tender_model.propensity`). Fitted on the first half of 2026,
tested on the second half (328,283 pairs, 945 bids):

| Model | AUC |
|---|---:|
| Frequency table (used) | 0.908 |
| Logistic regression on the same counts, fitted 2024–2025 | 0.889 |
| How active the company is, nothing else | 0.810 |

Calibration on the test half:

| Predicted | Observed | Pairs |
|---:|---:|---:|
| 0.2% | 0.1% | 324,320 |
| 8.1% | 8.9% | 2,277 |
| 14.8% | 15.9% | 895 |
| 24.3% | 16.2% | 402 |
| 33.1% | 28.0% | 389 |

**Test 4: the top cells** (pre-registered before running; output
`propensity_candidates.json`). The top cells hold 100–500 pairs per half
year and move more than chance between halves (2–3 earlier bids for the
buyer and 3–5 on the work: 26% bid in the first half, 14% in the second;
4+ and 6+: 33% and 28%). On the 792 test pairs the current table puts at
20%+ (22.0% bid):

| Candidate | Predicted on those pairs, minus observed | AUC |
|---|---:|---:|
| P0, current table | +6.7 points | 0.908 |
| P1, each cell shrunk to its row (empirical Bayes) | +5.4 | 0.908 |
| P2, the four cells with 2+ bids for the buyer and 3+ on the work merged | +2.6 | 0.908 |
| P3, current table + isotonic recalibration | +4.6 | 0.908 |

All three qualify (log-loss not worse than P0); P2 has the smallest gap
and goes to the forward stage, on tenders published after 23 Nov 2026
(`scripts/propensity_forward.py`, first reading at 150 tenders, decision at
300). It is still optimistic on the pairs it itself puts at 20%+: 24.5%
predicted, 19.2% bid. Until the verdict the page keeps P0, with "likely"
above 20% and the limit stated.

Fitted on older data (2024–2025) the probabilities were too high on late
2026: bidding habits drift as more companies and tenders enter, so the
production table uses the most recent year. Even for its most regular buyer
and work, a company bids on about one tender in three.

Production table (all of 2026), chance of bidding:

| Earlier bids for the buyer (rows), on the work in the region (columns) | 0 | 1–2 | 3–5 | 6+ |
|---|---:|---:|---:|---:|
| 0 | 0.0% | 0.5% | 1.3% | 3.1% |
| 1 | 0.4% | 7.3% | 11.8% | 19.2% |
| 2-3 | 1.0% | 9.2% | 19.5% | 20.1% |
| 4+ | 2.0% | 9.8% | 15.5% | 30.6% |

**What the probability can and cannot say.** Even with a long history with
the buyer and the work, a company bids on about one tender in four or five;
above 20% the data cannot separate companies (a smooth model fitted on the
same data predicts 35% where 24% bid). Companies with the same history get
the same number, and that is correct, not a rounding artefact.

**How the lead list uses it.** A new tender counts as a reason to call this
week when the chance is 10% or more: about fifty times a random company
(0.2%), and pairs scored 10–20% on the test half bid 16% of the time. The
dot is green at 20%+ and amber at 10–20%.

**Sales angles** (`tender_model.calls.angles`). Each pairs a fact from the
data with an offer that is something Brickanta states it does (brickanta.com,
checked 24 Nov 2026: product page and the Spentab customer story). Every
angle has its own offer; a lead gets every angle its numbers support:

| Angle | When | Offer | Where Brickanta says it |
|---|---|---|---|
| Long shot ahead | at the forecast crowding of a tender they may bid on (6+ bids or fewer), their win rate is more than 3 points below the average (5+ earlier bids at that level) | a bid/no-bid report before pricing | product, "Decide Whether to Bid" |
| Good odds ahead | same, win rate more than 3 points above the average | a contract check before signing, to protect margins | Spentab: compares the proposed contract with the rest of the contract documents before signing |
| Known buyer, few wins | the new tender's buyer: 3+ earlier bids, at most a quarter won | load their past bids for this buyer into Brickanta, so what the buyer asked for before is checked in the new bid | product, "Take Project Experience With You" |
| Winning less this year | 2026 win rate at least 10 points below 2024–2025 (5+ bids in each) | a drawings-vs-specifications check, so errors don't reach the price | Spentab: contradictions surface before they reach the estimate |
| Many lost bids | loss rate at least 5 points above the average | a qualification check (requirements against their references) before pricing | changelog, 6 Nov 2026: requirements compared with what the company can show |
| High volume | 3× the average tenders a year | read each tender as it lands, so the team prices more | Spentab: reads each tender as soon as it lands in SharePoint |
| Just won | a win announced in the last 60 days (award notice published; decision date if unknown) | subcontract packages drafted from the tender documents | product, "Work Packages That Follow Your Process" (procurement packages, subcontract drafts) |
| Busy year | 5+ contracts won in 2026 | change-order (ÄTA) tracking: agreed vs changed, with sources | Brickanta: changes and ÄTA (what was planned vs what changed) |

Considered and left out: "big contract won" (contract review with case-law
search) because the largest award values are often framework ceilings, so
the signal is not reliable; "quality-scored tenders" (requirement
extraction) because the link from the share of quality-scored tenders to
needing requirement extraction is indirect. The share is shown as a fact in
the lead's record instead.

Up to three angles are shown in full per lead, so a caller has alternatives
if the first does not land; any others are listed by title.

The tender angle is symmetric so that no combination is left out: crowded
and weak (long shot), crowded and strong (good odds), thin and weak (long
shot), thin and strong (good odds); within 3 points of the average, or with
fewer than 5 earlier bids at that level, no tender angle (tested in
`tests/test_calls.py`).

**Which companies are leads.** Brickanta says it is built for larger
contractors and property owners, with plans for mid-sized builders and for
growth and large companies (brickanta.com, 24 Nov 2026). The filter keeps
the contractor side of that: every active account with 5+ bids whose
typical tender (median value of the tenders it bid on) is 50 MSEK or more.
A national group (Skanska, NCC, Peab, Veidekke, JM, Svevia) is one account:
its companies' bids are added up under the one with the most bids (no
tender had two companies of one group among its bidders). An account is a
lead when it has at least one angle. All hot and warm leads are shown, and
the ten cold ones with the most lost bids a year. (Earlier versions started
from the account list of section 4, then kept only regional and mid-size
companies and listed the groups apart.)

Why the median tender value: TED has no headcount or turnover, and neither
does Bolagsverket's bulk file or SCB's business register (SCB gives the
industry code only). Value won is distorted by framework ceilings. Across
the 279 active accounts with 5+ bids the median tender value is bimodal:
most accounts sit below 10 MSEK (mostly specialist trades, SNI 43) or above
50 MSEK (mostly general and civil contractors, SNI 41–42), with few in
between, so the cut falls in the gap. Limits: it measures the size of the
projects, not of the company (a large firm doing many small jobs falls
below, e.g. a national installer at 48 MSEK); TED sees only public tenders
above the EU threshold; and property owners and developers do not bid, so
that half of the stated customer base is not in this data at all.

**Classes.** Strong lead: at least 1.5× the average tenders a year (about 8)
and at least one angle. Hot: a strong lead with a reason to call that
expires and is reliable: a win announced in the last 60 days (they buy
subcontracts now, then the window closes), or a long shot / known buyer on
a new tender they bid on with a 20%+ chance (green dot; at 10–20% it is not
reliable enough). Warm: a strong lead with any other angle. Cold: the rest.
Among the tenders a lead may bid on, the one giving a tender-tied angle is
preferred, then the most likely.

**Order.** Hot by urgency: fewest days left to act, i.e. days to the tender
deadline, or days left in the 60 after a win, whichever is sooner; hot
leads whose tender has no published deadline come last. Warm and cold by
lost bids a year, the size of the problem. Rejected: ordering by the number
of angles (rewards many weak angles over one strong one) and a combined
score (hard to explain on a call). The order is stated in the page key.
This is a working hypothesis, to be checked with the sales team.

**Why a count, not a share, for "known buyer".** The offer is to reuse what
the buyer asked for in earlier tenders, so its value grows with the number
of that buyer's tenders the company has read, not with their share of its
work: a company with 300 bids and 10 for one buyer has ten tenders to learn
from (3%); one with 2 bids, both for that buyer, has two (100%). The row
shows the count against the average for companies that bid for that buyer.

**Why a yearly trend, not a losing streak.** A streak resets with one win
and depends on the order of decisions; the change in win rate between 2026
and 2024–2025 (5+ bids in each) uses all bids and says whether things are
getting worse.

A competitor is shown when it beat the company at least twice and has a
10%+ chance of bidding on the same tender.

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
  regional and mid-size firms apart from national groups (the lead list
  above treats groups differently). Each has a brief.
  These are descriptive facts about past bids, not predictions.

### What the lead list says about bid cost, and what it cannot

A company's own bid costs are not public. The lead list shows a rough
range: lost bids × 0.4–1.0% of the company's median contract value. The
range is the optimistic-to-conservative scenario range of
[thresholds.md](thresholds.md), the same one the page uses for the EU cost
of losing bids, around the published figures for bid preparation as a
share of contract value (Swedish fixed-price tenders 0.5–1.0%, interview
study; UK survey average 0.57%). The median keeps one very large
framework from dominating. It is not fitted to the company: a large
contractor with an in-house estimating team may sit at the low end, a small
one buying outside help at the high end, and the published surveys find the
share higher on smaller projects. It is an order of magnitude for a sales
conversation, labelled as such, not a measurement.

The lead list sets that cost against the value the company won (wins ×
the median value of the contracts it won). Read against a margin, this is
the decision rule of section 4 (bid if win chance × margin > bid cost)
seen from the company's side: if the share is above their margin, the lost
bids cost more than the won ones earn. It is shown as a detail for the
call, not as an angle, because it rests on three estimates: the bid-cost
range (which alone doubles the figure), the medians, and a margin nobody
outside the company knows. Published contractor margins run from 0.2% to
4.7% ([thresholds.md](thresholds.md)), so the share is coloured red only
above 5% (almost surely a loss on bidding) and green below 2%; in between
it is neutral and becomes a question for the call: what margin do you
make?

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
