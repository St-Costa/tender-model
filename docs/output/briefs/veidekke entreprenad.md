# veidekke entreprenad

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 51, wins 11, expected 11.02.
- Strength (hierarchical posterior): +0.53±0.35 (post.).
- Bids with p < 20% (won): 29 (2).
- Avoidable cost (base c=0.6%, M=3%): 12.7 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 70066133, 'c=0.006,M=0.03': 12699010, 'c=0.004,M=0.04': 2094719}.
- Usually against: skanska sverige (18), peab sverige (13), ncc sverige (12), peab anläggning (11), grk sverige (9).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 10, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 29, 'wins_lost': 2}, {'threshold': 0.3, 'bids_saved': 38, 'wins_lost': 6}, {'threshold': 0.5, 'bids_saved': 51, 'wins_lost': 11}].

## Low-probability tenders
- p=6% 277721-2025 Ale kommun 15 bidders 400 MSEK
  https://ted.europa.eu/en/notice/277721-2025/xml
- p=6% 283850-2025 Ale kommun 15 bidders 40 MSEK
  https://ted.europa.eu/en/notice/283850-2025/xml
- p=7% 739273-2024 Umeå kommun 12 bidders 82 MSEK
  https://ted.europa.eu/en/notice/739273-2024/xml