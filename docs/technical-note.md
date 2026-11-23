# Technical note: who loses effort on public tenders, and when to call

## 1. Problem

A wrong bid/no-bid decision costs `c` (bid preparation) for a gain of
`p·M` (win probability × margin). Bid iff `p > c/M`. With sourced
scenarios (base c=0.6%, M=3%) the threshold is p*=20%; sensitivity grid in
`docs/model/thresholds.md`. The model estimates `p` from public TED data;
the account list ranks firms by avoidable bid cost Σ(c−p·M)·value.

## 2. Data

5,129 Swedish construction awards (2023–2026) → 1,508 usable tenders
(1,153 single-lot + 355 recovered multi-lot slices via eForms XML, winner
only on unambiguous org/name match; 1,084 ambiguous lots dropped), ~5,900
bids. 2023 contributes 0 usable (pre-eForms schema). Europe 2025: 9,082
rows across 7 countries; 7,597 German modifications. Lineage in
`data/raw/*_summary.json`; filters tested in `tests/test_tenders.py`,
XML parser tested in `tests/test_multilot.py`.

## 3. Model

Conditional logit P(i wins)=exp(θᵢₐ)/Σexp(θⱼₐ), θᵢₐ=θᵢ+β·xᵢₐ with three
firm×tender features (CPV fit — fragile, home region, buyer history).
Hierarchical prior θᵢ~Normal(μ,τ), NUTS: τ̄≈0.5, top strengths with ±0.4–0.5
intervals. Auction reading: winner's discount slope on ln(n) −0.092, 95% CI
[−0.155,−0.028] pooled (n=4,067; DEU and FRA significant per-country),
range-based σ̂ 6–16% by country — the two s estimates agree.

## 4. Validation (honest)

Train 2024–25 → test 2026: primary model 1.303 vs 1/n 1.284 vs history
1.369. The gate fails: the model is calibrated but not sharper than
uniform out of sample (τ² grid confirms: more shrinkage always better,
never beating uniform). Per plan, Europe is the main part; briefs are
labelled descriptive in-sample fits with unchecked bankruptcy status and
lower-bound costs.

## 5. Outputs

Ranked account list + 30 one-page briefs (`docs/output/`), Europe chart
and dispersion map, weekly ex-ante signal (Poisson count + cell propensity
+ Monte Carlo), German variant radar demo (5,561 additional works / 1,933
unforeseen; DB Netz AG 3,336 mods), all in one static page rebuilt by
`scripts/build_page.py`.

## 6. Limits and next

No losing prices (redacted), no below-threshold tenders, no buy-likelihood
(CRM outcomes needed), modifications linkable at 1.3% (pre-2025 originals),
recovered lots carry selection bias (single distinguishable winner only).
Next: finer CPV-6/lot-text features, wired bankruptcy gate (Bolagsverket
HVD), LLM cause classifier with hand-check.
