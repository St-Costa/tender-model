# svevia

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 145, wins 39, expected 39.83.
- Bids with p < 20% (won): 42 (4).
- Avoidable cost (base c=0.6%, M=3%): 6.5 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 81735700, 'c=0.006,M=0.03': 6528909, 'c=0.004,M=0.04': 490130}.
- Usually against: peab anläggning (48), terranor (46), peab asfalt (29), ncc industry (23), nyab infrastruktur (16).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 9, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 42, 'wins_lost': 4}, {'threshold': 0.3, 'bids_saved': 89, 'wins_lost': 17}, {'threshold': 0.5, 'bids_saved': 137, 'wins_lost': 34}].

## Low-probability tenders
- p=6% 806589-2026 Kretslopp och vatten 9 bidders 96 MSEK
  https://ted.europa.eu/en/notice/806589-2026/xml
- p=7% 831473-2025 Västerås stad 9 bidders 73 MSEK
  https://ted.europa.eu/en/notice/831473-2025/xml
- p=7% 81444-2025 Linköpings kommun 5 bidders 50 MSEK
  https://ted.europa.eu/en/notice/81444-2025/xml