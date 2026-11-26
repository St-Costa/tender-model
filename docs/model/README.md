# The model, layer by layer

One auction model covers the whole project. In a first-price tender bids
scatter around the cost of the work and the lowest wins; read one way it
says who wins (Sweden, where every bidder is published), read another it
says how far the winning bid falls below the estimate (Europe, where the
number of bidders and the winning bid are published). Every layer exists
because an output uses it.

Results: [results.md](results.md). Tests fixed in advance:
[preregistration.md](preregistration.md). Data: [ted.md](../data/ted.md).

## Layer 0: one tender

Trafikverket, railway works, five tenders: Nordic Railway Construction,
Infranord, Prador Infra, Strukton Rail, Infrakraft. Nordic Railway wins.
For every usable Swedish tender we know who bid and who won, not the losing
prices (redacted). 1,508 tenders from 2024 to November 2026.

## Layer 1: who wins (conditional logit)

Each firm *i* has a strength in tender *a*, θᵢₐ = θᵢ + β·xᵢₐ, and wins with
its share of strength among those present:

P(*i* wins *a*) = exp(θᵢₐ) / Σⱼ∈S(a) exp(θⱼₐ)

(the multi-player form of Bradley–Terry / Elo). The features xᵢₐ must vary
between bidders of the same tender, or they cancel: work-type fit, NUTS
distance from the firm's usual region, earlier bids with the same buyer,
average size of the opponents. Code: `tender_model.model`,
`tender_model.features`.

**Finding:** out of sample this does not beat θ = 0, i.e. "1 in n". That
null is what the rest of the project builds on.

## Layer 2: why this formula (from auction to logit)

Firm *i*'s log bid: log bidᵢₐ = mₐ − δᵢₐ − s·gᵢₐ, with mₐ the consensus
cost, δᵢₐ the firm's cost advantage, gᵢₐ standard Gumbel noise and s the
dispersion of bids. The lowest bid wins. With Gumbel noise the win
probability is exactly layer 1 with θᵢₐ = δᵢₐ / s (McFadden). Consequences:

1. A strength is a cost advantage in percent: δ = s·θ.
2. The winning log bid sits s·(ln n + γ) below consensus, so
   log(winner / estimate) falls linearly in ln n with slope −s. Buyers'
   optimism moves only the intercept, one per country.
3. s can be measured twice: from that slope, and from the spread of bids
   (layer 2b). Different data, same parameter.

### Layer 2b: dispersion from the bid range

Where the lowest and highest bids are published: σ̂ = (log max − log min) /
d₂(n), d₂(n) the expected range of n standard normals; s = σ̂ / (π/√6).
Code: `tender_model.dispersion`.

**Finding:** slope −0.165 [−0.187, −0.144] (median regression, country
intercepts); s from ranges 0.05–0.12. Same order of magnitude; the slope is
steeper.

## Layer 3: firms with little data (hierarchical prior)

A firm with three bids and no wins is not "strength −∞". θᵢ = τ·zᵢ,
zᵢ ~ Normal(0, 1), centred to sum to zero, τ estimated (NumPyro, NUTS, four
chains). The out-of-sample model uses the MAP with τ² fixed at 0.5 and a
grid over τ² as a check.

**Finding:** τ = 1.13 in hindsight; firm differences do not persist from
one year to the next (correlation 0.12).

## Layer 4: how many will bid (crowding)

Before a bid/no-bid decision the competitors are unknown. Since winning is
about 1/n, the number of bidders carries the forecastable part. Negative
binomial regression on fields known at publication; ex-ante win chance
E[1/n]. Code: `tender_model.crowding`.

**Finding:** beats the average on 2026, test fixed in advance (+0.061 log
score per tender, [0.026, 0.094]). Poisson and a richer model (buyer
history, region, finer CPV) do not beat it (Test 3).

## Layer 5: the decision rule

Bidding pays if p·M > c (bid cost c and margin M as shares of contract
value). With p ≈ 1/n: bid if n < M/c. Base scenario c = 0.6%, M = 3%: fewer
than six bidders; sources and the other scenarios in
[thresholds.md](thresholds.md). The expected cost of a long shot, beyond
its expected margin, is (c − M/n)·value. Code: `tender_model.decision`.

## Layer 6: validation

- Win model: fit 2024 → temperature 2025 → test 2026, against 1 in n and
  historical win rate, log-loss and Brier, bootstrap interval of the
  difference, reliability table, year-to-year persistence. Then a forward
  test on awards published after the freeze.
- Crowding model: pre-registered, fit 2024–2025, test 2026, log score with
  bootstrap interval, calibration by decile.
- Europe: three estimators side by side; the two measures of s compared.

If a model does not beat its baseline, that is the result.

## Outputs

| Output | Built from | Answers |
|---|---|---|
| Account list and briefs (Sweden) | Layers 1 (as 1/n), 5 | Who spends most on long shots, with their own tenders as evidence |
| Weekly signal | Layer 4 on new competition notices | Which tenders this week will be crowded, and who usually bids on them |
| Europe chart and table | Layers 2, 2b | How much the winning bid falls as bidders grow, by country |
| Change orders, Germany (page part 3) | Modification notices | Who modifies contracts and the declared reasons |

## Known limits

- Only Sweden publishes all bidders, so firm-level outputs are Swedish.
- TED covers tenders above the EU threshold (works ≈ €5.5M); costs are a
  lower bound and small firms are barely visible.
- Firms choose which tenders to enter: the rule speaks about bids made, not
  tenders skipped.
- Nothing here measures whether a firm would buy software.
- Published modifications are approved ones; disputed change orders are not
  visible.
