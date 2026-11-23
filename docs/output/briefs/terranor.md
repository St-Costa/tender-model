# terranor

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 57, wins 11, expected 12.06.
- Strength (hierarchical posterior): +0.17±0.35 (post.).
- Bids with p < 20% (won): 32 (2).
- Avoidable cost (base c=0.6%, M=3%): 6.1 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 64768564, 'c=0.006,M=0.03': 6058467, 'c=0.004,M=0.04': 94785}.
- Usually against: svevia (46), peab anläggning (37), presis vägdrift (12), nyab infrastruktur (8), baltazar agro (7).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 6, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 32, 'wins_lost': 2}, {'threshold': 0.3, 'bids_saved': 48, 'wins_lost': 5}, {'threshold': 0.5, 'bids_saved': 57, 'wins_lost': 11}].

## Low-probability tenders
- p=4% 363369-2026 Jönköping Energi AB 14 bidders 2 MSEK
  https://ted.europa.eu/en/notice/363369-2026/xml
- p=8% 126003-2025 Älmhults kommun 6 bidders 29 MSEK
  https://ted.europa.eu/en/notice/126003-2025/xml
- p=9% 81444-2025 Linköpings kommun 5 bidders 50 MSEK
  https://ted.europa.eu/en/notice/81444-2025/xml