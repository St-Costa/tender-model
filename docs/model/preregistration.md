# Pre-registered tests

Written and committed **before** the tests below were run. The commit that
adds this file is the timestamp. Any change made after seeing a test result
is listed at the bottom under "Deviations", with the reason.

Why this file exists: the 2026 test set of the bid-win model was used
several times while the model was being developed (two specifications, a
prior-scale grid, a temperature fit). A result obtained on it after that
cannot be read as a clean out-of-sample test. The two tests below avoid that
problem: one uses data never scored before, the other uses data that does
not exist yet.

## Test 1: how many firms will bid (crowding model)

**Question.** On the day a tender is published, can we predict how many
tenders it will receive better than by assuming the average?

**Population.** Swedish construction award notices (CPV 45), eForms schema,
single lot, with the number of tenders received published (BT-759 = `tenders`,
value ≥ 1). One row per notice. Frameworks and single-bid tenders are included:
the question is about all tenders, not only the ones the bid-win model uses.

**Split.** Fit on notices published in 2024 and 2025. Test on notices
published in 2026 (to 23 Nov 2026). No model of the number of tenders has
been scored on 2026 before this file.

**Model.** Negative binomial regression (NB2, log link), with these
predictors, all known on publication day:

| Predictor | Definition |
|---|---|
| log estimated value | log of the estimated value (lot, else procedure); missing → train median, plus a missing flag |
| price only | the award criteria are price only |
| open procedure | procedure type is open |
| framework agreement | the lot is a framework agreement |
| Stockholm | place of performance in Stockholm county (NUTS SE110) |
| work type | CPV group: 4521 buildings, 4522 engineering structures, 4523 roads and rail, 4532–4533 installation, other 45 (reference) |

Dispersion α is estimated on the training set. Fitted by maximum likelihood.

**Baseline.** The same negative binomial with an intercept only (training
mean and dispersion).

**Primary metric.** Mean log predictive probability of the observed number
of tenders, on the 2026 test set.

**Pass rule.** The model passes if its mean log score is higher than the
baseline's **and** the 95% interval of the paired difference (bootstrap over
test notices, 2,000 resamples, seed 0) excludes zero.

**Reported but not used to decide:** mean absolute error; calibration by
decile of predicted mean; Brier score of P(n ≥ 6).

**If it fails,** it is reported as failed, and the weekly signal shows the
historical average number of bidders by work type instead of a model.

## Test 2: who wins, on tenders not yet awarded (forward test)

**Question.** Does the bid-win model beat "1 in n" on awards that did not
exist when the model was frozen?

**Frozen specifications** (code at the commit that adds the forward-test
script):

- **A, minimal:** conditional logit with no firm strength and one feature,
  the firm's previous bids with the same buyer, log(1 + count).
- **B, primary:** the current primary specification: firm strength with a
  Normal(0, 0.5) prior, plus four firm × tender features (work-type fit,
  NUTS distance, history with the buyer, size of the opponents; see
  [results.md](results.md)). Fitted on 2024–2025; temperature fitted on
  2026.

A is fitted on all usable Swedish tenders published up to and including
23 Nov 2026. The script is
[scripts/forward_test.py](../../scripts/forward_test.py); its output, with
the frozen coefficients, is [forward_test.json](forward_test.json).

**Test set.** Usable Swedish award notices (same filter as the model)
published **after 23 Nov 2026**.

**Metric and rule.** Log-loss against "1 in n". A specification passes if
its log-loss is lower and the 95% paired bootstrap interval of the
difference (2,000 resamples, seed 0) excludes zero. First reading at 150
test tenders; decision at 300 (about seven months at the 2026 rate).

## Test 3: a better crowding model? (written 25 Nov 2026, before any of it was run)

**Question.** Does a richer model of the number of tenders received beat the
Test 1 model, and how much better could any model do?

**Why the design has two stages.** The 2026 notices were used once, to score
Test 1. None of the candidates below has been scored on them, but the
candidates were chosen knowing the Test 1 result, so a gain on 2026 is a
screen, not proof. Proof is the forward stage, on notices that did not exist
when this file was committed.

**Population.** As Test 1 (single-lot Swedish CPV 45 award notices with the
number of tenders received).

**Candidates** (all fitted by maximum likelihood):

| | Model |
|---|---|
| C0 | Test 1 model, unchanged (NB2, Test 1 predictors) |
| C1 | Poisson, Test 1 predictors |
| C2 | NB2, Test 1 predictors plus: buyer history; region; finer work type |

C2's added predictors, all known on publication day:

- **Buyer history:** log of the buyer's shrunk mean number of tenders over
  its other notices, divided by the training mean:
  log((Σ n + 5·m̄) / (k + 5) / m̄), with k the buyer's other training notices
  and m̄ the training mean. Training rows leave their own notice out; test
  rows use every training notice of the buyer. An unseen buyer gets 0.
  Buyer names are matched after the cleaning used elsewhere (lower case,
  entities decoded).
- **Region:** NUTS 2 dummies SE21, SE22, SE23, SE31, SE32, SE33 (SE11 is
  already the Stockholm flag; reference: SE12, national and missing).
- **Finer work type:** a dummy for each five-digit CPV code with at least 30
  training notices in 2024–2025: 45000, 45210, 45211, 45233, 45262, 45300,
  50000 (counts of notices only; no outcome was looked at to pick them).

Left out, with the reason: season and contract duration (the cached TED
fields have neither the publication date nor the duration; adding them
means a new download of every year); a gradient-boosted tree with Poisson
loss (it needs a new dependency, does not make the reasoning simpler, and
with 1,359 training notices and these few categorical fields a clear gain
is unlikely; it would also need a separate dispersion model to give a log
score).

**Stage 1 (screen, 2026).** Fit on 2024–2025, score on 2026, as Test 1.
Metrics for every candidate: mean log score with the paired bootstrap
interval of the difference from C0 (2,000 resamples, seed 0), mean absolute
error, Brier score of P(n ≥ 6), calibration by decile. A candidate goes to
stage 2 only if its log score beats C0 and the interval excludes zero; if
both C1 and C2 qualify, the higher log score goes.

**Error floor (reported, not a test).** For each 2026 notice, with C0's
fitted mean μ: the expected absolute error E|Y − μ| if Y were negative
binomial with C0's α (all leftover spread is noise), and if Y were Poisson
(all of it could be explained). The first is the floor for a model that
knows the true mean of each tender under the fitted dispersion; the second
the floor if every bit of extra spread were predictable. The useful gain
lies between C0's error and these.

**Stage 2 (forward).** The selected candidate and C0, both refitted on all
notices up to 23 Nov 2026 and frozen, are scored on notices published after
23 Nov 2026. Pass: higher mean log score than C0, 95% paired bootstrap
interval excluding zero. First reading at 300 notices, decision at 600
(about six months). Until the decision the page keeps C0. If no candidate
qualifies in stage 1, there is no stage 2 and C0 stays.

## Test 4: bidding chance above 20% (written 25 Nov 2026, before any of it was run)

**Question.** The bidding-chance table (section 2b of
[results.md](results.md)) is calibrated up to 20% and optimistic above. Can
it be made calibrated at the top without losing its ranking?

**Why two stages.** The first/second half of 2026 split is the one that
showed the problem, so it is used, and a fix chosen on it is a screen. The
forward stage uses tenders published after 23 Nov 2026.

**Candidates** (same pairs, same cells):

| | Model |
|---|---|
| P0 | current table: bid rate per cell, half a bid of prior at the overall rate |
| P1 | empirical Bayes: each cell shrunk to its row (same earlier bids for the buyer) with a beta prior of strength m, one m for all cells, chosen by the beta-binomial marginal likelihood of the fit data |
| P2 | coarser top: the four cells with 2+ earlier bids for the buyer and 3+ on the work in the region merged into one |
| P3 | P0 then isotonic recalibration: the map is fitted on out-of-fold predictions inside the fit data (fit half cut in two by publication order, each part scored by a table fitted on the other) and applied to P0 |

**Stage 1 (screen).** Fit on the first half of 2026, score on the second,
as now. Metrics: AUC; log-loss with a bootstrap interval of the difference
from P0, resampling tenders (pairs of one tender are not independent),
2,000 resamples, seed 0; and the **top gap**: on the pairs that P0 puts at
20% or more, mean predicted chance minus observed bid rate. The set is
fixed by P0's cells so every candidate is judged on the same pairs.

A candidate qualifies if its top gap is smaller in size than P0's, its AUC
is at most 0.005 below P0's, and its log-loss is not worse than P0's (the
interval of the difference does not lie entirely on the worse side). Among
qualifiers, the smallest top gap goes to stage 2.

**Stage 2 (forward).** The selected candidate and P0, fitted on all of 2026
up to 23 Nov and frozen, are scored on usable single-lot awards published
after 23 Nov 2026, with candidates and history as in production. Pass: top
gap smaller in size than P0's and AUC at most 0.005 below. First reading at
150 tenders, decision at 300 (same pace as Test 2). Until then the page
keeps P0 and the "likely" label above 20%, with its limit stated.

## Deviations

- **Specification B, before the forward test started:** the feature
  "Trafikverket × non-price criterion" was removed. It has the same value
  for every bidder in a tender, so it cancels in the softmax and its
  coefficient is not identified (it was estimated as exactly 0). Predictions
  are identical with and without it (checked to 1e-10 in log-loss).
