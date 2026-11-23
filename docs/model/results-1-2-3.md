# Batches 1–2–3: results on real TED data

Frozen: `data/raw/download_summary.json` + `build_summary.json`
(not in git; regenerable via `scripts/build_dataset.py --all`).
Numbers below are from `docs/model/validation.json` and
`docs/model/europe.json`, both generated — no hand-copied figures.

## Day 1 — data

- Swedish usable tenders: **1,153** (raw 5,129 → 22%), 4,791 bids, 1,217 firms.
- Rejections: winner-count 1,811 (multi-winner / no-winner notices),
  framework 1,090, multi-lot 445, missing-count 372, single-tenderer 244,
  count-mismatch 14.
- By year: 2024: 203, 2025: 460, 2026: 490, **2023: 0** (pre-eForms schema —
  structured bidder fields start late 2023, so 2023 cannot train the model).
- Europe 2025 corpus: 9,082 rows with n + (lowest/highest/estimate);
  complete winner+estimate rows for the slope: 4,067.
- Note: `SWE-awards-2025` was downloaded twice (once in the SE loop, once
  in the EU loop); harmless cache duplication, deduped at DB build.

## Day 2 — bid-win gate: FAILED (reported, not hidden)

Split: train 2024–2025 (663 tenders, 851 firms) → test 2026
(490 tenders, 693 firms). Strength-only MAP, prior Normal(0, 0.5).

| Model | Log-loss ↓ | Brier ↓ |
|---|---|---|
| Conditional logit (strength only) | 1.327 | 0.713 |
| Uniform 1/n | **1.300** | **0.701** |
| Historical win rate (Laplace-smoothed) | 1.403 | 0.745 |

`passes_gate: false`. Calibration is reasonable (bin 0.14–0.29:
predicted 0.208 vs empirical 0.210; top bin overconfident 0.636 vs 0.50
on n=56), so the model is honest but not sharper than 1/n out of sample.

Why: firm strength alone cannot separate bidders in new tenders; most
2026 firms are thinly seen in training and shrink to the prior; no tender
features yet (CPV fit, region, buyer history, price-vs-quality). Per
`docs/plan.md`, the European dispersion work therefore becomes the main
part; layers 1+3 need features + full hierarchical fit (Day 4–5 scope).

## Day 3 — Europe: pooled slope holds, segments noisy

- Pooled winner-discount slope on ln(n): **−0.092 (n=4,067)**,
  vs the −0.10 reference. R² is tiny (0.002) — expected: buyer
  optimism/pessimism shifts the intercept, only the slope tests the model.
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
