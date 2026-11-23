# ncc sverige

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 167, wins 35, expected 35.25.
- Strength (hierarchical posterior): +0.52±0.25 (post.).
- Bids with p < 20% (won): 92 (6).
- Avoidable cost (base c=0.6%, M=3%): 90.8 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 420785538, 'c=0.006,M=0.03': 90762011, 'c=0.004,M=0.04': 10402997}.
- Usually against: skanska sverige (61), peab sverige (57), bygg dialog (34), peab anläggning (24), byggpartner i dalarna (18).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 26, 'wins_lost': 2}, {'threshold': 0.2, 'bids_saved': 92, 'wins_lost': 6}, {'threshold': 0.3, 'bids_saved': 130, 'wins_lost': 22}, {'threshold': 0.5, 'bids_saved': 160, 'wins_lost': 31}].

## Low-probability tenders
- p=5% 277721-2025 Ale kommun 15 bidders 400 MSEK
  https://ted.europa.eu/en/notice/277721-2025/xml
- p=5% 283850-2025 Ale kommun 15 bidders 40 MSEK
  https://ted.europa.eu/en/notice/283850-2025/xml
- p=7% 165243-2026 Grums kommun 7 bidders 0 MSEK
  https://ted.europa.eu/en/notice/165243-2026/xml