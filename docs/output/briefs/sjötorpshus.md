# sjötorpshus

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 13, wins 1, expected 1.57.
- Strength (hierarchical posterior): +0.31±0.48 (post.).
- Bids with p < 20% (won): 11 (0).
- Avoidable cost (base c=0.6%, M=3%): 5.4 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 14816519, 'c=0.006,M=0.03': 5387589, 'c=0.004,M=0.04': 984722}.
- Usually against: peab sverige (7), jsb construction (5), skanska sverige (4), betbygg sverige (3), ed bygg sverige (3).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 6, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 11, 'wins_lost': 0}, {'threshold': 0.3, 'bids_saved': 13, 'wins_lost': 1}, {'threshold': 0.5, 'bids_saved': 13, 'wins_lost': 1}].

## Low-probability tenders
- p=6% 74097-2025 Eskilstuna Kommunfastigheter Aktiebolag 14 bidders 250 MSEK
  https://ted.europa.eu/en/notice/74097-2025/xml
- p=6% 437405-2025 Karlstads kommun 7 bidders 229 MSEK
  https://ted.europa.eu/en/notice/437405-2025/xml
- p=8% 854097-2025 Eskilstuna Kommunfastigheter Aktiebolag 8 bidders 37 MSEK
  https://ted.europa.eu/en/notice/854097-2025/xml