# jsb construction

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 43, wins 3, expected 4.09.
- Strength (hierarchical posterior): +0.03±0.41 (post.).
- Bids with p < 20% (won): 39 (2).
- Avoidable cost (base c=0.6%, M=3%): 18.8 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 46228090, 'c=0.006,M=0.03': 18776325, 'c=0.004,M=0.04': 6565921}.
- Usually against: peab sverige (16), thage i skåne (7), byggmästar´n i skåne (6), skanska sverige (6), treano bygg (6).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 26, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 39, 'wins_lost': 2}, {'threshold': 0.3, 'bids_saved': 43, 'wins_lost': 3}, {'threshold': 0.5, 'bids_saved': 43, 'wins_lost': 3}].

## Low-probability tenders
- p=3% 247089-2026#LOT-1 Höörs Fastighetsaktiebolag 15 bidders 90 MSEK
  https://ted.europa.eu/en/notice/247089-2026#LOT-1/xml
- p=3% 299629-2024 Uppsala Kommun Skolfastigheter AB 12 bidders 82 MSEK
  https://ted.europa.eu/en/notice/299629-2024/xml
- p=4% 399580-2026 Region Skåne, Regionfastigheter 11 bidders 250 MSEK
  https://ted.europa.eu/en/notice/399580-2026/xml