# arcona

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 26, wins 4, expected 4.89.
- Strength (hierarchical posterior): +0.26±0.36 (post.).
- Bids with p < 20% (won): 18 (2).
- Avoidable cost (base c=0.6%, M=3%): 6.4 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 31656314, 'c=0.006,M=0.03': 6415415, 'c=0.004,M=0.04': 912497}.
- Usually against: in3prenör (7), winge byggnadsaktiebolag (6), boetten bygg (5), peab sverige (5), mvb öst (5).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 4, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 18, 'wins_lost': 2}, {'threshold': 0.3, 'bids_saved': 23, 'wins_lost': 2}, {'threshold': 0.5, 'bids_saved': 25, 'wins_lost': 3}].

## Low-probability tenders
- p=6% 320590-2026 Uppsala kommun skol- och omsorgsfastigheter AB 8 bidders 250 MSEK
  https://ted.europa.eu/en/notice/320590-2026/xml
- p=6% 76434-2026 Uppsala kommun skol- och omsorgsfastigheter AB 8 bidders 60 MSEK
  https://ted.europa.eu/en/notice/76434-2026/xml
- p=6% 80297-2026 Uppsala kommun skol- och omsorgsfastigheter AB 6 bidders 90 MSEK
  https://ted.europa.eu/en/notice/80297-2026/xml