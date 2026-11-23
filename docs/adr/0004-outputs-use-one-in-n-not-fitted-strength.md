# ADR 0004: Outputs use "1 in n", not fitted firm strength

- Status: accepted
- Date: 2026-11-23

## Context

The plan ranked accounts by avoidable bid cost, Σ (c − p·M)·value over bids with p < c/M, with p from the bid-win model. The model had to beat "1 in n" out of sample first. It did not: on 2026 its best version is indistinguishable from 1 in n (+0.005 log-loss, 95% interval [−0.006, +0.015]), and firms' win surplus does not persist from one year to the next (correlation 0.12). Per-bid probabilities from the model would rank firms by noise.

## Decision

- Account list, briefs and the weekly signal use p = 1/n once the bidders are known, and E[1/n] from the crowding model before they are.
- The decision rule becomes "a bid is a long shot when n > M/c" (six or more bidders at the base scenario). Its cost uses the same formula with p = 1/n.
- The fitted model stays in the repository as the evidence for this choice, frozen and scored on new awards (forward test). If it passes, this ADR is revisited.

## Alternatives considered

- **Use the model anyway, labelled as descriptive.** The first version of the briefs did this, with a disclaimer on every page. A reader cannot use a number that comes with "do not trust this".
- **Search for a specification that beats 1 in n on 2026.** The 2026 set had already been used several times; a win found that way would not be credible. New specifications go to the forward test instead.
- **Drop the Swedish part and lead with Europe.** The plan's fallback. Rejected because the null result is itself useful: it makes the number of bidders the variable to forecast, which turned out to be forecastable.

## Consequences

- The account list needs no fitted model and can be explained in one sentence.
- Firm-level claims are limited to facts about past bids (how many, against how many bidders, with what result). The outputs never call a firm strong or weak.
- The ranking depends on the assumed bid cost and margin; every brief shows three scenarios.
