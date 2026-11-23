# arcona

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 29, wins 7, expected 6.97.
- Strength (hierarchical posterior): +0.26±0.36 (post.).
- Bids with p < 20% (won): 12 (3).
- Avoidable cost (base c=0.6%, M=3%): 5.5 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 34125494, 'c=0.006,M=0.03': 5500113, 'c=0.004,M=0.04': 42523}.
- Usually against: in3prenör (10), mvb öst (8), ncc sverige (7), skanska sverige (7), winge byggnadsaktiebolag (6).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 3, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 12, 'wins_lost': 3}, {'threshold': 0.3, 'bids_saved': 22, 'wins_lost': 5}, {'threshold': 0.5, 'bids_saved': 28, 'wins_lost': 6}].

## Low-probability tenders
- p=9% 76434-2026 Uppsala kommun skol- och omsorgsfastigheter AB 8 bidders 60 MSEK
  https://ted.europa.eu/en/notice/76434-2026/xml
- p=10% 320590-2026 Uppsala kommun skol- och omsorgsfastigheter AB 8 bidders 250 MSEK
  https://ted.europa.eu/en/notice/320590-2026/xml
- p=10% 80297-2026 Uppsala kommun skol- och omsorgsfastigheter AB 6 bidders 90 MSEK
  https://ted.europa.eu/en/notice/80297-2026/xml