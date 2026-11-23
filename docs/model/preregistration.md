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

## Deviations

- **Specification B, before the forward test started:** the feature
  "Trafikverket × non-price criterion" was removed. It has the same value
  for every bidder in a tender, so it cancels in the softmax and its
  coefficient is not identified (it was estimated as exactly 0). Predictions
  are identical with and without it (checked to 1e-10 in log-loss).
