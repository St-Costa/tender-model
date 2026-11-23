# ncc sverige

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 167, wins 35, expected 35.24.
- Strength (hierarchical posterior): +0.72±0.52 (post.).
- Bids with p < 20% (won): 94 (7).
- Avoidable cost (base c=0.6%, M=3%): 90.1 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 416894143, 'c=0.006,M=0.03': 90073209, 'c=0.004,M=0.04': 10737370}.
- Usually against: skanska sverige (61), peab sverige (57), bygg dialog (34), peab anläggning (24), byggpartner i dalarna (18).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 30, 'wins_lost': 2}, {'threshold': 0.2, 'bids_saved': 94, 'wins_lost': 7}, {'threshold': 0.3, 'bids_saved': 130, 'wins_lost': 22}, {'threshold': 0.5, 'bids_saved': 159, 'wins_lost': 31}].

## Low-probability tenders
- p=5% 277721-2025 Ale kommun 15 bidders 400 MSEK
  https://ted.europa.eu/en/notice/277721-2025/xml
- p=5% 283850-2025 Ale kommun 15 bidders 40 MSEK
  https://ted.europa.eu/en/notice/283850-2025/xml
- p=7% 771861-2026 Fortifikationsverket 13 bidders 45 MSEK
  https://ted.europa.eu/en/notice/771861-2026/xml