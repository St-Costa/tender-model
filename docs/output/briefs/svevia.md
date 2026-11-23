# svevia

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 171, wins 43, expected 43.78.
- Strength (hierarchical posterior): +0.53±0.27 (post.).
- Bids with p < 20% (won): 75 (8).
- Avoidable cost (base c=0.6%, M=3%): 9.0 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 93283130, 'c=0.006,M=0.03': 8960402, 'c=0.004,M=0.04': 599394}.
- Usually against: peab anläggning (48), terranor (46), peab asfalt (41), ncc industry (33), skanska industrial solutions (20).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 18, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 75, 'wins_lost': 8}, {'threshold': 0.3, 'bids_saved': 108, 'wins_lost': 18}, {'threshold': 0.5, 'bids_saved': 162, 'wins_lost': 37}].

## Low-probability tenders
- p=5% 806589-2026 Kretslopp och vatten 9 bidders 96 MSEK
  https://ted.europa.eu/en/notice/806589-2026/xml
- p=7% 831473-2025 Västerås stad 9 bidders 73 MSEK
  https://ted.europa.eu/en/notice/831473-2025/xml
- p=7% 709981-2025 Fortifikationsverket 9 bidders 62 MSEK
  https://ted.europa.eu/en/notice/709981-2025/xml