# österling bygg

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 6, wins 0, expected 1.04.
- Strength (hierarchical posterior): -0.23±1.08 (post.).
- Bids with p < 20% (won): 2 (0).
- Avoidable cost (base c=0.6%, M=3%): 30.1 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 71503625, 'c=0.006,M=0.03': 30110496, 'c=0.004,M=0.04': 7347328}.
- Usually against: byggpartner i dalarna (5), skanska sverige (3), bygg dialog (2), ncc construction sverige (2), peab sverige (2).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 2, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 2, 'wins_lost': 0}, {'threshold': 0.3, 'bids_saved': 6, 'wins_lost': 0}, {'threshold': 0.5, 'bids_saved': 6, 'wins_lost': 0}].

## Low-probability tenders
- p=8% 398097-2026 Upphandlingscenter Falun Borlänge-regionen 9 bidders 7500 MSEK
  https://ted.europa.eu/en/notice/398097-2026/xml
- p=9% 764054-2025 Upphandlingscenter Falun Borlänge-regionen 8 bidders 700 MSEK
  https://ted.europa.eu/en/notice/764054-2025/xml