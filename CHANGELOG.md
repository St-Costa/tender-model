# Changelog

All notable changes to this project are documented here. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versioning follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- TED pipeline: sequential client with 429 backoff and raw cache, usable-tender filter, DuckDB store, multi-lot recovery from eForms XML (+355 lots)
- Company identity resolved by organisation number: 1,418 spellings → 1,320 companies, readable display names, `firms` table
- Bid-win model: conditional logit with firm strength and four firm × tender features, hierarchical NumPyro fit (four chains, R-hat and ESS reported), out-of-sample validation against 1 in n and historical win rate, bootstrap interval of the difference, year-to-year persistence
- Pre-registered tests (`docs/model/preregistration.md`): crowding model (negative binomial on publication-day fields, passed on 2026) and a forward test of the frozen win model on awards published after 23 Nov 2026
- Europe: winner's discount against ln(n) by median regression with country intercepts and bootstrap interval, OLS for comparison, range-based dispersion by country
- Account list and briefs from the long-shot rule (p ≈ 1/n), national groups listed apart
- Weekly signal on new competition notices, with a stored forecast registry
- Bidding-chance model (pre-registered Test 4) and Swedish lead classification: Hot / Warm / Cold with the reasons behind each lead
- German change orders linked to their contracts (2022–2026), contractor and buyer tables, leads from change orders
- German tender corrections (2025–2026): corrections by buyer and topic, leads from corrected tenders
- Static page in four parts built from the generated JSON; technical note; ADR 0004

### Fixed

- Page printed "None" for missing inputs; the build now fails if an input is missing
- Duplicate companies in the account list (same organisation number under several names, `&amp;` not decoded)
- Two non-identified terms removed from the bid-win model (a tender-level feature and a tender-level random effect)
- European slope biased towards zero by estimates copied from the winning bid; excluded, both versions reported
- TED links pointed to raw XML and broke on lot suffixes; they now point to the readable notice page
- `make lint` did not cover `scripts/`

### Removed

- Participation model (replaced by the crowding model) and an unused iXBRL parser
- Keyword sub-tags and unverified values from the change-order analysis
