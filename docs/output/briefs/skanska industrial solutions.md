# skanska industrial solutions

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 38, wins 5, expected 6.07.
- Strength (hierarchical posterior): +0.15±0.71 (post.).
- Bids with p < 20% (won): 31 (3).
- Avoidable cost (base c=0.6%, M=3%): 6.5 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 31813687, 'c=0.006,M=0.03': 6529700, 'c=0.004,M=0.04': 111486}.
- Usually against: peab asfalt (32), ncc industry (28), svevia (20), peab anläggning (3), sandahls grus & asfalt (3).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 1, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 31, 'wins_lost': 3}, {'threshold': 0.3, 'bids_saved': 37, 'wins_lost': 5}, {'threshold': 0.5, 'bids_saved': 38, 'wins_lost': 5}].

## Low-probability tenders
- p=6% 168086-2026 Trafikverket Myndighet 5 bidders 77 MSEK
  https://ted.europa.eu/en/notice/168086-2026/xml
- p=10% 250326-2026 Trafikverket Myndighet 5 bidders 48 MSEK
  https://ted.europa.eu/en/notice/250326-2026/xml
- p=11% 210106-2024#LOT-2 Trafikverket Myndighet 5 bidders 89 MSEK
  https://ted.europa.eu/en/notice/210106-2024#LOT-2/xml