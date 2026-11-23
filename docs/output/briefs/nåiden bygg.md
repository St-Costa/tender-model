# nåiden bygg

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 15, wins 1, expected 1.95.
- Strength (hierarchical posterior): +0.15±0.53 (post.).
- Bids with p < 20% (won): 13 (1).
- Avoidable cost (base c=0.6%, M=3%): 4.9 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 12980137, 'c=0.006,M=0.03': 4887854, 'c=0.004,M=0.04': 1099090}.
- Usually against: rekab entreprenad (11), peab sverige (10), skanska sverige (5), ncc sverige (5), of bygg (4).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 8, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 13, 'wins_lost': 1}, {'threshold': 0.3, 'bids_saved': 13, 'wins_lost': 1}, {'threshold': 0.5, 'bids_saved': 15, 'wins_lost': 1}].

## Low-probability tenders
- p=5% 510057-2025 Fortifikationsverket 11 bidders 80 MSEK
  https://ted.europa.eu/en/notice/510057-2025/xml
- p=5% 510601-2025 Fortifikationsverket 11 bidders 80 MSEK
  https://ted.europa.eu/en/notice/510601-2025/xml
- p=6% 272867-2026 Bostaden i Umeå AB 6 bidders 114 MSEK
  https://ted.europa.eu/en/notice/272867-2026/xml