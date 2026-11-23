# brixly

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 34, wins 5, expected 5.73.
- Strength (hierarchical posterior): +0.25±0.38 (post.).
- Bids with p < 20% (won): 25 (2).
- Avoidable cost (base c=0.6%, M=3%): 6.8 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 23397975, 'c=0.006,M=0.03': 6822653, 'c=0.004,M=0.04': 1467919}.
- Usually against: rune adielsson byggnads (16), peab sverige (10), skanska sverige (8), gbj bygg väst (7), ncc sverige (6).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 6, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 26, 'wins_lost': 2}, {'threshold': 0.3, 'bids_saved': 32, 'wins_lost': 3}, {'threshold': 0.5, 'bids_saved': 34, 'wins_lost': 5}].

## Low-probability tenders
- p=4% 277721-2025 Ale kommun 15 bidders 400 MSEK
  https://ted.europa.eu/en/notice/277721-2025/xml
- p=4% 283850-2025 Ale kommun 15 bidders 40 MSEK
  https://ted.europa.eu/en/notice/283850-2025/xml
- p=8% 96022-2025 UDDEVALLAHEM, BOSTADSSTIFTELSEN 8 bidders 132 MSEK
  https://ted.europa.eu/en/notice/96022-2025/xml