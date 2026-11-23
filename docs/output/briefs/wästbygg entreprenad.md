# wästbygg entreprenad

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 13, wins 1, expected 1.4.
- Strength (hierarchical posterior): +0.35±0.49 (post.).
- Bids with p < 20% (won): 13 (1).
- Avoidable cost (base c=0.6%, M=3%): 7.8 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 21733109, 'c=0.006,M=0.03': 7835768, 'c=0.004,M=0.04': 1200091}.
- Usually against: peab sverige (9), serneke sverige (6), jsb construction (5), byggmästar´n i skåne (4), nimab entreprenad (4).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 7, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 13, 'wins_lost': 1}, {'threshold': 0.3, 'bids_saved': 13, 'wins_lost': 1}, {'threshold': 0.5, 'bids_saved': 13, 'wins_lost': 1}].

## Low-probability tenders
- p=5% 74097-2025 Eskilstuna Kommunfastigheter Aktiebolag 14 bidders 250 MSEK
  https://ted.europa.eu/en/notice/74097-2025/xml
- p=7% 298770-2024 Marks kommun 8 bidders 150 MSEK
  https://ted.europa.eu/en/notice/298770-2024/xml
- p=8% 399580-2026 Region Skåne, Regionfastigheter 11 bidders 250 MSEK
  https://ted.europa.eu/en/notice/399580-2026/xml