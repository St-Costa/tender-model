# peab anläggning

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 144, wins 32, expected 32.64.
- Strength (hierarchical posterior): +0.39±0.26 (post.).
- Bids with p < 20% (won): 76 (12).
- Avoidable cost (base c=0.6%, M=3%): 16.1 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 149889340, 'c=0.006,M=0.03': 16124853, 'c=0.004,M=0.04': 716472}.
- Usually against: svevia (48), terranor (37), skanska sverige (30), ncc sverige (22), grk sverige (12).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 15, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 76, 'wins_lost': 12}, {'threshold': 0.3, 'bids_saved': 105, 'wins_lost': 18}, {'threshold': 0.5, 'bids_saved': 138, 'wins_lost': 29}].

## Low-probability tenders
- p=5% 771861-2026 Fortifikationsverket 13 bidders 45 MSEK
  https://ted.europa.eu/en/notice/771861-2026/xml
- p=5% 739273-2024 Umeå kommun 12 bidders 82 MSEK
  https://ted.europa.eu/en/notice/739273-2024/xml
- p=7% 687333-2024 Markaryds kommun 10 bidders 100 MSEK
  https://ted.europa.eu/en/notice/687333-2024/xml