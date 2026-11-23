# peab anläggning

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 160, wins 32, expected 32.67.
- Strength (hierarchical posterior): +0.39±0.26 (post.).
- Bids with p < 20% (won): 91 (12).
- Avoidable cost (base c=0.6%, M=3%): 17.1 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 157935541, 'c=0.006,M=0.03': 17108525, 'c=0.004,M=0.04': 1197630}.
- Usually against: svevia (48), terranor (37), skanska sverige (30), ncc sverige (24), grk sverige (12).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 27, 'wins_lost': 2}, {'threshold': 0.2, 'bids_saved': 91, 'wins_lost': 12}, {'threshold': 0.3, 'bids_saved': 131, 'wins_lost': 19}, {'threshold': 0.5, 'bids_saved': 154, 'wins_lost': 29}].

## Low-probability tenders
- p=4% 750726-2026#LOT-1 Göteborgs Begravningssamfällighet 13 bidders 10 MSEK
  https://ted.europa.eu/en/notice/750726-2026#LOT-1/xml
- p=4% 750726-2026#LOT-2 Göteborgs Begravningssamfällighet 13 bidders 10 MSEK
  https://ted.europa.eu/en/notice/750726-2026#LOT-2/xml
- p=4% 771861-2026 Fortifikationsverket 13 bidders 45 MSEK
  https://ted.europa.eu/en/notice/771861-2026/xml