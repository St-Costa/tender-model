# hmb construction

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 24, wins 4, expected 4.04.
- Strength (hierarchical posterior): +0.50±0.43 (post.).
- Bids with p < 20% (won): 16 (2).
- Avoidable cost (base c=0.6%, M=3%): 5.2 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 24654645, 'c=0.006,M=0.03': 5195445, 'c=0.004,M=0.04': 509486}.
- Usually against: byggpartner i dalarna (10), peab sverige (10), ncc sverige (9), byggmäster i mälardalen (7), tuna entreprenad (5).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 5, 'wins_lost': 2}, {'threshold': 0.2, 'bids_saved': 16, 'wins_lost': 2}, {'threshold': 0.3, 'bids_saved': 20, 'wins_lost': 2}, {'threshold': 0.5, 'bids_saved': 24, 'wins_lost': 4}].

## Low-probability tenders
- p=6% 405677-2026 Fortifikationsverket 14 bidders 94 MSEK
  https://ted.europa.eu/en/notice/405677-2026/xml
- p=6% 299629-2024 Uppsala Kommun Skolfastigheter AB 12 bidders 82 MSEK
  https://ted.europa.eu/en/notice/299629-2024/xml
- p=8% 409282-2026 Svenska Kraftnät 10 bidders 107 MSEK
  https://ted.europa.eu/en/notice/409282-2026/xml