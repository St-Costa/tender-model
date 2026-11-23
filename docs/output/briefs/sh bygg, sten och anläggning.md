# sh bygg, sten och anläggning

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 20, wins 2, expected 2.84.
- Strength (hierarchical posterior): +0.19±0.41 (post.).
- Bids with p < 20% (won): 17 (2).
- Avoidable cost (base c=0.6%, M=3%): 5.1 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 19074700, 'c=0.006,M=0.03': 5054646, 'c=0.004,M=0.04': 518852}.
- Usually against: peab anläggning (8), salboheds bygg och anläggningstjänst (4), arcona (3), byggmästargruppen stockholm bmg (3), winge byggnadsaktiebolag (3).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 5, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 17, 'wins_lost': 2}, {'threshold': 0.3, 'bids_saved': 19, 'wins_lost': 2}, {'threshold': 0.5, 'bids_saved': 20, 'wins_lost': 2}].

## Low-probability tenders
- p=5% 90876-2026 Trafikverket Myndighet 9 bidders 136 MSEK
  https://ted.europa.eu/en/notice/90876-2026/xml
- p=7% 831473-2025 Västerås stad 9 bidders 73 MSEK
  https://ted.europa.eu/en/notice/831473-2025/xml
- p=8% 600498-2025 Sandviken Energi AB 8 bidders 7 MSEK
  https://ted.europa.eu/en/notice/600498-2025/xml