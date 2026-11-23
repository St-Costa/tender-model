# peab sverige

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 187, wins 36, expected 36.03.
- Strength (hierarchical posterior): +0.34±0.27 (post.).
- Bids with p < 20% (won): 127 (13).
- Avoidable cost (base c=0.6%, M=3%): 68.9 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 339411715, 'c=0.006,M=0.03': 68856188, 'c=0.004,M=0.04': 5310018}.
- Usually against: skanska sverige (59), ncc sverige (57), bygg dialog (29), rekab entreprenad (27), floden byggnads (20).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 23, 'wins_lost': 1}, {'threshold': 0.2, 'bids_saved': 127, 'wins_lost': 13}, {'threshold': 0.3, 'bids_saved': 155, 'wins_lost': 21}, {'threshold': 0.5, 'bids_saved': 182, 'wins_lost': 34}].

## Low-probability tenders
- p=4% 277721-2025 Ale kommun 15 bidders 400 MSEK
  https://ted.europa.eu/en/notice/277721-2025/xml
- p=4% 283850-2025 Ale kommun 15 bidders 40 MSEK
  https://ted.europa.eu/en/notice/283850-2025/xml
- p=6% 102849-2026#LOT-1 Laholmshem AB 12 bidders 90 MSEK
  https://ted.europa.eu/en/notice/102849-2026#LOT-1/xml