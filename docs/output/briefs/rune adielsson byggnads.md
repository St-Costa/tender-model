# rune adielsson byggnads

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 27, wins 3, expected 3.87.
- Strength (hierarchical posterior): +0.18±0.41 (post.).
- Bids with p < 20% (won): 23 (0).
- Avoidable cost (base c=0.6%, M=3%): 6.2 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 17878567, 'c=0.006,M=0.03': 6227384, 'c=0.004,M=0.04': 1429926}.
- Usually against: brixly (16), peab sverige (11), skanska sverige (7), bygg dialog (7), ncc sverige (6).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 10, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 23, 'wins_lost': 0}, {'threshold': 0.3, 'bids_saved': 24, 'wins_lost': 0}, {'threshold': 0.5, 'bids_saved': 27, 'wins_lost': 3}].

## Low-probability tenders
- p=4% 277721-2025 Ale kommun 15 bidders 400 MSEK
  https://ted.europa.eu/en/notice/277721-2025/xml
- p=4% 283850-2025 Ale kommun 15 bidders 40 MSEK
  https://ted.europa.eu/en/notice/283850-2025/xml
- p=6% 165243-2026 Grums kommun 7 bidders 0 MSEK
  https://ted.europa.eu/en/notice/165243-2026/xml