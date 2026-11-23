# Batches 1–2–3: results on real TED data

Frozen: `data/raw/download_summary.json` + `build_summary.json`
(not in git; regenerable via `scripts/build_dataset.py --all`).
Numbers below are from `docs/model/validation.json` and
`docs/model/europe.json`, both generated — no hand-copied figures.

## Day 1 — data

- Swedish usable tenders: **1,508** (1,153 single-lot from raw 5,129 + **355
  recovered multi-lot slices** from 445 multi-lot notices via eForms XML;
  recovery rule: per-lot bidders from TenderingParty chains, winner ONLY on
  unambiguous org-number/name match — 1,084 lots dropped as ambiguous, 130
  single-bidder, 0 XML failures).
- Selection bias (stated, not hidden): recovered lots are those where a
  single notice-level winner bid — typically smaller/specialized lots.
  The gate below is reported on the full 1,508.
- Rejections (single-lot path): winner-count 1,811, framework 1,090,
  multi-lot 445 (now partly recovered), missing-count 372,
  single-tenderer 244, count-mismatch 14.
- By year: 2024: 203, 2025: 460, 2026: 490, **2023: 0** (pre-eForms schema —
  structured bidder fields start late 2023, so 2023 cannot train the model).
- Europe 2025 corpus: 9,082 rows with n + (lowest/highest/estimate);
  complete winner+estimate rows for the slope: 4,067.
- Note: `SWE-awards-2025` was downloaded twice (once in the SE loop, once
  in the EU loop); harmless cache duplication, deduped at DB build.

## Day 2 — gate: FAILED (reported, not hidden)

Split: train 2024–2025 (927 tenders) → test 2026 (581 tenders),
after multi-lot recovery. Primary spec (sign-stable + ablated):
strength + cpv_fit / home_nuts3 / buyer_hist.

| Model | Log-loss ↓ | Brier ↓ |
|---|---|---|
| Primary 3-feature | 1.303 | 0.703 |
| Uniform 1/n | **1.284** | **0.695** |
| Historical win rate (Laplace) | 1.369 | 0.732 |

(Full ablation in `validation.json`: + size_fit, + firm_size/price,
strength-only all 1.31–1.35; temperature T≈0.3 explodes to ~1.7;
τ² grid 0.25→1.293, 0.5→1.303, 1.0→1.323, 2.0→1.357:
stronger shrinkage monotonically better yet never beats 1/n.)
Caveat new in this run: cpv_fit β flipped to −0.01 (was +0.05 pre-recovery;
recovered lots share the notice-level CPV, diluting the signal) while home
(+0.26) and buyer (+0.24) stay positive — the CPV4 definition is fragile
and needs CPV-6/lot-text before any GTM use.

Why: firm strength barely separates bidders in new tenders; most 2026
firms are thinly seen in training and shrink to the prior. Per
`docs/plan.md`, the European dispersion work therefore stays the main
part.

## Day 4–5 — participation (descriptive) + account list

- Count model (Poisson on log value / price / Stockholm) and cell-backed
  propensity (NUTS2 x CPV2 x criterion with global backoff) are implemented
  and tested on synthetic data (`src/tender_model/participation.py`);
  ex-ante Monte Carlo is available but not yet wired to the weekly signal.
- `scripts/build_accounts.py` ranks firms with ≥5 bids by avoidable cost at
  base (c=0.6%, M=3%, p*=20%) with the 3-scenario sensitivity grid, primary
  3-feature spec, and hierarchical strength intervals in every brief. Top:
  peab sverige (151 bids, 26 wins, 26.4 expected, 71.6 MSEK base; 226.4
  conservative / 10.0 optimistic). `weekly_signal.py` scores the 20 most
  recent 2026 tenders by decision date (no more numeric-prefix proxy).
  Descriptive fitted values, not predictions to sell on.
- Full hierarchical NUTS (300+300, all tenders → `docs/model/hierarchical.json`):
  pre-recovery τ̄=0.545, 356 firms ≥3 bids (top baltazar agro +1.61±0.50,
  rekab +1.32±0.37); post-recovery τ̄=1.17, 497 firms. The jump is a
  modelling artefact to read honestly: lots from one notice share bidder
  sets and unobserved notice shocks, so they are NOT independent — the
  pooled fit overstates spread. Rankings (means) stay usable; intervals
  are conservative (wide). A notice-level random effect is the proper fix,
  out of scope for this round.

## Day 3 — Europe: pooled slope holds, segments noisy

- Pooled winner-discount slope on ln(n): **−0.092, 95% CI [−0.155, −0.028]
  (n=4,067)** — significant, vs the −0.10 reference. R² is tiny (0.002) —
  expected: buyer optimism/pessimism shifts the intercept, only the slope
  tests the model. Per-country: DEU −0.20 [−0.26, −0.14] and FRA −0.36
  [−0.57, −0.16] significant; ESP, POL, SWE, BEL inconclusive (CI covers 0);
  NLD +0.09 [−0.79, +0.97] pure noise — excluded from every claim.
- Range-based σ̂ medians reproduce the reference table:
  BE 8.3% (ref 8.5), ES 6.0% (6.3), NL 10.4% (11.6), PL 12.8% (12.8),
  SE 13.7% (15.0), DE 15.9% (15.9).
- Caveats per country: NLD slope +0.09 (wrong sign, n=159 — likely
  estimate-vs-value mix); FRA σ̂ on n=16 only (lowest/highest rarely
  published); SWE slope −0.065 on n=468. The two s estimates agree in
  magnitude, not per segment — the structural check passes at pooled level.

## What this means for the GTM story

- Do **not** present account rankings yet: the win model has no
  out-of-sample edge without features. Say so in every demo.
- **Can** present: Sweden has 1,153 modellable tenders with full bidder
  lists; bid dispersion by country/segment is real and quantified
  (s ≈ 0.09–0.16); the threshold machinery (c/M scenarios in
  `docs/model/thresholds.md`) is sourced and ready for when the model
  earns its gate.
- Next (out of 1–2–3 scope): tender features x_ia, full NumPyro fit with
  intervals, participation model, then re-run the gate.
