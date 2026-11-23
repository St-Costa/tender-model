# Changelog

All notable changes to this project are documented here. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versioning follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- TED pipeline: sequential client with 429 backoff + raw cache, usable-tender filter, org-number/name linking, DuckDB store, build script + pipeline doc (Day 1: 1,508 usable tenders after multi-lot recovery)
- Primary 3-feature spec with ablation (cpv/home/buyer kept; size_fit, firm_size, temperature rejected with evidence), slope CIs, τ² sensitivity grid, decision-date recency, posterior intervals in briefs
- Bid-win model: conditional logit + MAP, 3-feature spec (cpv/home/buyer), NumPyro hierarchical fit with intervals, temperature attempted and rejected, out-of-sample gate vs 1/n and history (Day 2: gate fails, reported)
- Europe dispersion: winner-discount slope with 95% CIs (pooled −0.092 [−0.155,−0.028]) + range-based σ̂ medians (Day 3)
- Sourced c/M scenarios (base 0.6%/3% → p*=20%) and Bolagsverket/SCB company-status gate doc
- Participation model + ex-ante Monte Carlo, weekly signal on newest 2026 tenders by decision date, account list + 30 briefs with posterior intervals (Day 4-5)
- German variant radar demo: 7,597 mods, cause taxonomy, keyword subtags, buyer/contractor tables + 2 briefs (Day 6)
- Static page (`docs/output/index.html`, no-dep SVG) + regenerate/hosting README (Day 7), technical note (Day 8)

### Fixed

- Removed dead propensity stub, SWE-2025 double download, numeric-prefix recency proxy (now decision date); rejected size_fit, firm_size and temperature scaling with documented evidence
- Multi-lot recovery via eForms XML: per-lot bidder chains (TPA→ORG→name+companyID), winner only on unambiguous org/name match (445 notices → 355 usable lots, +31%; 1,084 ambiguous dropped with documented selection bias), tested parser + fixture

### Changed

### Removed
