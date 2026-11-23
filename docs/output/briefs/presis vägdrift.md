# presis vägdrift

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 12, wins 0, expected 1.39.
- Strength (hierarchical posterior): -0.04±0.51 (post.).
- Bids with p < 20% (won): 12 (0).
- Avoidable cost (base c=0.6%, M=3%): 8.1 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 25873002, 'c=0.006,M=0.03': 8070439, 'c=0.004,M=0.04': 443468}.
- Usually against: svevia (12), terranor (12), peab anläggning (11), infrakraft drift & underhåll sverige (3), infrakraft sverige (2).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 4, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 12, 'wins_lost': 0}, {'threshold': 0.3, 'bids_saved': 12, 'wins_lost': 0}, {'threshold': 0.5, 'bids_saved': 12, 'wins_lost': 0}].

## Low-probability tenders
- p=5% 162437-2026 Trafikverket Myndighet 6 bidders 100 MSEK
  https://ted.europa.eu/en/notice/162437-2026/xml
- p=9% 441746-2026 Trafikverket Myndighet 6 bidders 288 MSEK
  https://ted.europa.eu/en/notice/441746-2026/xml
- p=9% 297204-2026 Trafikverket Myndighet 5 bidders 267 MSEK
  https://ted.europa.eu/en/notice/297204-2026/xml