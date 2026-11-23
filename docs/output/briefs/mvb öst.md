# mvb öst

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 16, wins 2, expected 2.65.
- Strength (hierarchical posterior): +0.23±0.76 (post.).
- Bids with p < 20% (won): 12 (0).
- Avoidable cost (base c=0.6%, M=3%): 6.2 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 28620458, 'c=0.006,M=0.03': 6177819, 'c=0.004,M=0.04': 946698}.
- Usually against: arcona (8), bygg dialog (6), ncc sverige (6), skanska sverige (6), byggpartner i dalarna (5).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 6, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 12, 'wins_lost': 0}, {'threshold': 0.3, 'bids_saved': 15, 'wins_lost': 1}, {'threshold': 0.5, 'bids_saved': 16, 'wins_lost': 2}].

## Low-probability tenders
- p=7% 544856-2025 Eskilstuna Kommunfastigheter Aktiebolag 9 bidders 9 MSEK
  https://ted.europa.eu/en/notice/544856-2025/xml
- p=7% 415943-2026 Eskilstuna Kommunfastigheter Aktiebolag 8 bidders 55 MSEK
  https://ted.europa.eu/en/notice/415943-2026/xml
- p=8% 509430-2024 Fastighetskontoret 8 bidders 60 MSEK
  https://ted.europa.eu/en/notice/509430-2024/xml