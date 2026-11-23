# tl bygg

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 14, wins 1, expected 1.71.
- Strength (hierarchical posterior): +0.26±0.46 (post.).
- Bids with p < 20% (won): 13 (1).
- Avoidable cost (base c=0.6%, M=3%): 4.6 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 16009052, 'c=0.006,M=0.03': 4621257, 'c=0.004,M=0.04': 345991}.
- Usually against: byggconstruct (7), byggpartner i dalarna (7), in3prenör (6), arcona (4), sh bygg sten & anläggning (3).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 3, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 13, 'wins_lost': 1}, {'threshold': 0.3, 'bids_saved': 14, 'wins_lost': 1}, {'threshold': 0.5, 'bids_saved': 14, 'wins_lost': 1}].

## Low-probability tenders
- p=5% 299629-2024 Uppsala Kommun Skolfastigheter AB 12 bidders 82 MSEK
  https://ted.europa.eu/en/notice/299629-2024/xml
- p=8% 320590-2026 Uppsala kommun skol- och omsorgsfastigheter AB 8 bidders 250 MSEK
  https://ted.europa.eu/en/notice/320590-2026/xml
- p=9% 660536-2026 Solna stad 9 bidders 54 MSEK
  https://ted.europa.eu/en/notice/660536-2026/xml