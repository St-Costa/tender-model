# The model, layer by layer

One model covers both parts of the project. A bid-win model on Swedish tenders (who wins, given who competed) and a dispersion model on European tenders (how far apart the bids are) are two readings of the same first-price auction. Every layer has to produce something the outputs use; if it does not, it goes.

Data facts and filters: [docs/data/ted.md](../data/ted.md).

## Layer 0: what one tender looks like

Trafikverket, railway works, 5 tenders: Nordic Railway Construction, Infranord, Prador Infra, Strukton Rail, Infrakraft. Nordic Railway wins. For every Swedish tender we know **who bid** and **who won**, not the losing prices. Over 2023-2026 that is about 2,000 tenders.

## Layer 1: who wins (bid-win model)

Each firm *i* has a strength θᵢ. In tender *a* with bidder set *S(a)*, the probability of winning is its share of strength among those present:

P(*i* wins *a*) = exp(θᵢₐ) / Σⱼ∈S(a) exp(θⱼₐ)

This is a conditional logit (Bradley-Terry / Plackett-Luce first choice, the multi-player version of Elo). It fixes the main flaw of raw win rates: 1 win in 4 against small local firms is not 1 win in 4 against Skanska, Peab and NCC.

Strength varies with the tender: θᵢₐ = θᵢ + β·xᵢₐ, where xᵢₐ are features that change across tenders for the same firm: fit with the firm's usual work type (CPV), home region vs place of performance (NUTS 3), prior relationship with the buyer, price-only vs quality criterion, tender size relative to the firm's usual size.

**Output:** for every bid a firm made, the probability it had of winning.

## Layer 2: why this formula (from auction to logit)

Model a lowest-price tender. Firm *i*'s log bid in tender *a*:

log bidᵢₐ = mₐ − δᵢₐ − s·gᵢₐ

- mₐ: the tender's consensus cost
- δᵢₐ: firm *i*'s cost advantage
- gᵢₐ: i.i.d. standard Gumbel noise (estimation error, appetite for work)
- s: how dispersed bids are

The lowest bid wins. With Gumbel noise the win probability is **exactly** the layer-1 formula with θᵢₐ = δᵢₐ / s (McFadden's random-utility result). Three consequences:

1. **Strength becomes a cost advantage in percent:** δᵢ = s·θᵢ. Instead of "Skanska has strength 0.4", the output says "on this kind of work Skanska bids on average 4% below Peab".
2. **A testable prediction about the winner's discount.** The maximum of n i.i.d. Gumbel(0, s) variables is Gumbel(s·ln n, s), so the winning log bid sits s·(ln n + γ) below consensus. The winner's discount must grow linearly in ln(n) with slope −s. Checked on 1,315 tenders in 7 countries: slope ≈ −0.10 (reference numbers in [ted.md](../data/ted.md)). A biased estimate (optimistic or pessimistic buyers) only shifts the intercept, so the slope is robust even though estimated values are not.
3. **Two independent measures of the same parameter.** s ≈ 0.10 implies a log-bid standard deviation of s·π/√6 ≈ 13%. The range-based estimate from lowest and highest bids (layer 2b) gives medians between 6% and 16% by country. Different data, same order of magnitude: evidence that the model describes tenders, not just fits them.

### Layer 2b: dispersion from the bid range (Europe)

Where only the lowest bid, the highest bid and n are published: σ̂ = (max − min) / d₂(n), with d₂(n) the expected range of n standard normals (the quality-control constant), or its Gumbel equivalent. Estimated hierarchically by country × work type × buyer type, with robust handling of abnormally low bids.

**Output:** s per segment (where bids disperse most, i.e. where the documents leave the most cost uncertainty), the expected winner's discount in % and in euros, and the conversion of strength into % cost advantage.

## Layer 3: firms with little data (hierarchical Bayes)

A firm with 3 bids and 0 wins is not "strength −∞". Prior θᵢ ~ Normal(μ_group, τ²), with τ estimated from data and groups by firm type and size: small firms are pulled toward their group, large ones speak for themselves. Same for s: thin segments borrow strength from their country. Fitted with NumPyro (NUTS); every number comes with a credible interval.

**Output:** rankings that do not break on small firms, and an explicit "not enough data" instead of a guess.

## Layer 4: before the tender you don't know who will bid

Layer 1 conditions on the competitors, but a bid/no-bid decision is taken before they are known. Needed:

- a model of **how many** firms bid given the tender (negative binomial on work type, value, region, procedure)
- a model of **who** bids (each firm's propensity for that region and work type)
- the **ex-ante** win probability = expectation over possible competitor sets (Monte Carlo)

**Output:** a win probability computable on the day a tender is published.

## Layer 5: the decision and its value

Bidding pays if p·M > c, with M the expected margin if won and c the cost of preparing the bid (both as a share of contract value). So bid only if **p > c/M**. With c = 0.5% and M = 5% the threshold is p* = 10%. Firm selection depends only on the ratio c/M: one assumption, shown with a sensitivity table.

Per firm: **avoidable bid cost** = Σ (c − p·M)·value over bids made with p < p*. This is the size of the problem a better bid/no-bid decision solves for that firm. The **selectivity curve** (bids saved vs wins lost as the threshold moves) is the chart in the account brief.

## Layer 6: validation

- **Out of sample:** fit on 2023-2024, predict 2025-2026. Compare with two naive baselines ("1 in n" and historical win rate) on log-loss and Brier score.
- **Calibration:** tenders the model gives 20% are won about 20% of the time (reliability plot).
- **Structural checks:** the ln(n) slope and the range-based dispersion must agree (layer 2).

If the model does not beat the baselines, that is reported as the result.

## Outputs

| Output | Built from | Answers |
|---|---|---|
| Account list (Sweden) | Layers 1, 3, 5 | Who to call: firms ranked by avoidable bid cost, with the evidence |
| Account brief (one page per firm) | Layers 1-5 | Why: bids, wins, expected wins, selectivity curve, three low-probability tenders with TED links, usual competitors |
| Weekly signal | Layer 4 on newly published tenders | When: which firms are likely to bid this week, and at what odds |
| Europe chart and map | Layers 2, 2b | The winner's discount vs ln(n) in 7 countries; dispersion by country and work type |
| Variant radar (Germany, demo) | Contract modifications linked to awards | Which buyers and contractors generate the most change orders, and why (cause taxonomy) |

## Preliminary result (to be redone properly)

A one-hour version (layers 1 and 3 only: firm strength, no tender features; Sweden 2025, 460 tenders, 662 firms; fitted and scored **on the same data**, so optimistic; c = 0.5%, M = 5%):

| Firm | Bids | Wins | Bids with p < 10% (won) | Avoidable cost |
|---|---|---|---|---|
| Peab Sverige | 67 | 10 | 17 (0) | 5.3 MSEK |
| JSB Construction | 18 | 1 | 9 (0) | 2.6 MSEK |
| Brixly | 14 | 1 | 4 (0) | 1.4 MSEK |
| NCC Sverige | 47 | 12 | 6 (2) | 1.1 MSEK |
| Peab Anläggning | 61 | 9 | 12 (2) | 0.9 MSEK |

Produced by [scripts/exploration/example.py](../../scripts/exploration/example.py).

## Known limits

- Only Sweden publishes all bidders, so account-level outputs are Swedish.
- TED covers tenders above EU thresholds (works ≈ €5.5M). For large firms that is a slice of their bidding, so avoidable cost is a **lower bound**. Smaller firms bid mostly below threshold and are barely visible.
- Firms choose which tenders to enter: the model says which bids made were unlikely, nothing about tenders not entered.
- The model measures the cost of bidding, not the likelihood that a firm buys software.
- Published modifications are the approved, paid ones. Disputed change orders are not visible.
