# ssea svensk samverkansentreprenadaktiebolag

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 11, wins 4, expected 3.19.
- Strength (hierarchical posterior): +0.81±0.47 (post.).
- Bids with p < 20% (won): 5 (2).
- Avoidable cost (base c=0.6%, M=3%): 20.7 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 116806195, 'c=0.006,M=0.03': 20699505, 'c=0.004,M=0.04': 0}.
- Usually against: ncc sverige (6), bygg dialog (5), peab sverige (4), skanska sverige (4), jsb construction (2).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 0, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 5, 'wins_lost': 2}, {'threshold': 0.3, 'bids_saved': 7, 'wins_lost': 3}, {'threshold': 0.5, 'bids_saved': 10, 'wins_lost': 3}].

## Low-probability tenders
- p=12% 475019-2026 Eskilstuna Kommunfastigheter Aktiebolag 9 bidders 200 MSEK
  https://ted.europa.eu/en/notice/475019-2026/xml
- p=13% 296221-2026 Karlshamnsbostäder AB 9 bidders 44 MSEK
  https://ted.europa.eu/en/notice/296221-2026/xml
- p=14% 544856-2025 Eskilstuna Kommunfastigheter Aktiebolag 9 bidders 9 MSEK
  https://ted.europa.eu/en/notice/544856-2025/xml