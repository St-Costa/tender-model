# scandinavian roadconstruction

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 12, wins 0, expected 1.12.
- Strength (hierarchical posterior): +0.07±0.52 (post.).
- Bids with p < 20% (won): 12 (0).
- Avoidable cost (base c=0.6%, M=3%): 5.1 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 15638858, 'c=0.006,M=0.03': 5058942, 'c=0.004,M=0.04': 895660}.
- Usually against: peab anläggning (8), skanska sverige (7), salboheds bygg och anläggningstjänst (6), nyab mälardalen (5), bro & väg mälardalen (5).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 8, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 12, 'wins_lost': 0}, {'threshold': 0.3, 'bids_saved': 12, 'wins_lost': 0}, {'threshold': 0.5, 'bids_saved': 12, 'wins_lost': 0}].

## Low-probability tenders
- p=3% 771861-2026 Fortifikationsverket 13 bidders 45 MSEK
  https://ted.europa.eu/en/notice/771861-2026/xml
- p=5% 783421-2025 Trafikverket Myndighet 7 bidders 188 MSEK
  https://ted.europa.eu/en/notice/783421-2025/xml
- p=7% 606747-2024 Västerås stad 8 bidders 68 MSEK
  https://ted.europa.eu/en/notice/606747-2024/xml