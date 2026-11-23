# zengun

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 8, wins 2, expected 1.56.
- Strength (hierarchical posterior): +0.79±0.53 (post.).
- Bids with p < 20% (won): 6 (0).
- Avoidable cost (base c=0.6%, M=3%): 8.6 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 103190300, 'c=0.006,M=0.03': 8621099, 'c=0.004,M=0.04': 0}.
- Usually against: in3prenör (7), oljibe (4), bygg dialog (3), skanska sverige (3), sh bygg sten & anläggning (3).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 0, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 6, 'wins_lost': 0}, {'threshold': 0.3, 'bids_saved': 8, 'wins_lost': 2}, {'threshold': 0.5, 'bids_saved': 8, 'wins_lost': 2}].

## Low-probability tenders
- p=16% 735194-2025 Fortifikationsverket 5 bidders 330 MSEK
  https://ted.europa.eu/en/notice/735194-2025/xml
- p=17% 105219-2026 Fastighetskontoret 4 bidders 114 MSEK
  https://ted.europa.eu/en/notice/105219-2026/xml
- p=18% 78881-2025 Stockholms Konstnärliga Högskola 6 bidders 15000 MSEK
  https://ted.europa.eu/en/notice/78881-2025/xml