# peab anläggning

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 160, wins 32, expected 32.66.
- Strength (hierarchical posterior): +0.70±0.52 (post.).
- Bids with p < 20% (won): 91 (13).
- Avoidable cost (base c=0.6%, M=3%): 17.7 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 158334739, 'c=0.006,M=0.03': 17694802, 'c=0.004,M=0.04': 1113910}.
- Usually against: svevia (48), terranor (37), skanska sverige (30), ncc sverige (24), grk sverige (12).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 27, 'wins_lost': 2}, {'threshold': 0.2, 'bids_saved': 91, 'wins_lost': 13}, {'threshold': 0.3, 'bids_saved': 133, 'wins_lost': 19}, {'threshold': 0.5, 'bids_saved': 154, 'wins_lost': 29}].

## Low-probability tenders
- p=4% 750726-2026#LOT-1 Göteborgs Begravningssamfällighet 13 bidders 10 MSEK
  https://ted.europa.eu/en/notice/750726-2026#LOT-1/xml
- p=4% 750726-2026#LOT-2 Göteborgs Begravningssamfällighet 13 bidders 10 MSEK
  https://ted.europa.eu/en/notice/750726-2026#LOT-2/xml
- p=4% 739273-2024 Umeå kommun 12 bidders 82 MSEK
  https://ted.europa.eu/en/notice/739273-2024/xml