# ssea

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 6, wins 0, expected 0.57.
- Strength (hierarchical posterior): +0.13±1.03 (post.).
- Bids with p < 20% (won): 6 (0).
- Avoidable cost (base c=0.6%, M=3%): 34.2 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 74568624, 'c=0.006,M=0.03': 34227937, 'c=0.004,M=0.04': 11852578}.
- Usually against: bygg dialog (4), peab sverige (4), byggpartner i dalarna (3), skanska sverige (2), in3prenör (2).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 3, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 6, 'wins_lost': 0}, {'threshold': 0.3, 'bids_saved': 6, 'wins_lost': 0}, {'threshold': 0.5, 'bids_saved': 6, 'wins_lost': 0}].

## Low-probability tenders
- p=6% 398097-2026 Upphandlingscenter Falun Borlänge-regionen 9 bidders 7500 MSEK
  https://ted.europa.eu/en/notice/398097-2026/xml
- p=6% 186058-2025 Lejonfastigheter AB 11 bidders 200 MSEK
  https://ted.europa.eu/en/notice/186058-2025/xml
- p=7% 425156-2026 MKB Fastighets Aktiebolag 8 bidders 130 MSEK
  https://ted.europa.eu/en/notice/425156-2026/xml