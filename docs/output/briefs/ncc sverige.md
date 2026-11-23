# ncc sverige

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 130, wins 29, expected 29.05.
- Bids with p < 20% (won): 66 (4).
- Avoidable cost (base c=0.6%, M=3%): 62.2 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 310934446, 'c=0.006,M=0.03': 62185825, 'c=0.004,M=0.04': 2112090}.
- Usually against: skanska sverige (52), peab sverige (44), bygg dialog (25), peab anläggning (22), byggpartner i dalarna (15).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 16, 'wins_lost': 2}, {'threshold': 0.2, 'bids_saved': 66, 'wins_lost': 4}, {'threshold': 0.3, 'bids_saved': 103, 'wins_lost': 16}, {'threshold': 0.5, 'bids_saved': 125, 'wins_lost': 28}].

## Low-probability tenders
- p=6% 283850-2025 Ale kommun 15 bidders 40 MSEK
  https://ted.europa.eu/en/notice/283850-2025/xml
- p=6% 277721-2025 Ale kommun 15 bidders 400 MSEK
  https://ted.europa.eu/en/notice/277721-2025/xml
- p=8% 362195-2024 Vaggeryds kommun 11 bidders 97 MSEK
  https://ted.europa.eu/en/notice/362195-2024/xml