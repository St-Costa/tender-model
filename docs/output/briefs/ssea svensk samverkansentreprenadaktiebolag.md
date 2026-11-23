# ssea svensk samverkansentreprenadaktiebolag

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 16, wins 4, expected 3.7.
- Strength (hierarchical posterior): +0.91±0.75 (post.).
- Bids with p < 20% (won): 8 (2).
- Avoidable cost (base c=0.6%, M=3%): 43.0 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 147725004, 'c=0.006,M=0.03': 42982421, 'c=0.004,M=0.04': 69688}.
- Usually against: ncc sverige (11), skanska sverige (9), bygg dialog (8), byggpartner i dalarna (5), peab sverige (4).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 1, 'wins_lost': 1}, {'threshold': 0.2, 'bids_saved': 8, 'wins_lost': 2}, {'threshold': 0.3, 'bids_saved': 10, 'wins_lost': 3}, {'threshold': 0.5, 'bids_saved': 15, 'wins_lost': 3}].

## Low-probability tenders
- p=9% 475019-2026 Eskilstuna Kommunfastigheter Aktiebolag 9 bidders 200 MSEK
  https://ted.europa.eu/en/notice/475019-2026/xml
- p=10% 614884-2024#LOT-1 Huddinge Samhällsfastigheter AB 8 bidders 400 MSEK
  https://ted.europa.eu/en/notice/614884-2024#LOT-1/xml
- p=10% 614884-2024#LOT-2 Huddinge Samhällsfastigheter AB 8 bidders 400 MSEK
  https://ted.europa.eu/en/notice/614884-2024#LOT-2/xml