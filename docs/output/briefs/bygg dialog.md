# bygg dialog

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 53, wins 15, expected 14.24.
- Bids with p < 20% (won): 22 (3).
- Avoidable cost (base c=0.6%, M=3%): 41.5 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 222716185, 'c=0.006,M=0.03': 41526371, 'c=0.004,M=0.04': 319756}.
- Usually against: skanska sverige (29), ncc sverige (25), peab sverige (24), byggpartner i dalarna (18), rune adielsson byggnads (7).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 2, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 22, 'wins_lost': 3}, {'threshold': 0.3, 'bids_saved': 35, 'wins_lost': 5}, {'threshold': 0.5, 'bids_saved': 49, 'wins_lost': 11}].

## Low-probability tenders
- p=8% 277721-2025 Ale kommun 15 bidders 400 MSEK
  https://ted.europa.eu/en/notice/277721-2025/xml
- p=8% 283850-2025 Ale kommun 15 bidders 40 MSEK
  https://ted.europa.eu/en/notice/283850-2025/xml
- p=12% 403616-2024 AB Ängelholmslokaler 8 bidders 180 MSEK
  https://ted.europa.eu/en/notice/403616-2024/xml