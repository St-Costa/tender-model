# bygg dialog

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 67, wins 19, expected 18.22.
- Strength (hierarchical posterior): +0.85±0.33 (post.).
- Bids with p < 20% (won): 25 (3).
- Avoidable cost (base c=0.6%, M=3%): 47.0 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 245245310, 'c=0.006,M=0.03': 46998974, 'c=0.004,M=0.04': 245719}.
- Usually against: ncc sverige (34), skanska sverige (32), peab sverige (29), byggpartner i dalarna (21), t3 hus 2 (9).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 2, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 25, 'wins_lost': 3}, {'threshold': 0.3, 'bids_saved': 45, 'wins_lost': 7}, {'threshold': 0.5, 'bids_saved': 62, 'wins_lost': 14}].

## Low-probability tenders
- p=9% 277721-2025 Ale kommun 15 bidders 400 MSEK
  https://ted.europa.eu/en/notice/277721-2025/xml
- p=9% 283850-2025 Ale kommun 15 bidders 40 MSEK
  https://ted.europa.eu/en/notice/283850-2025/xml
- p=11% 165243-2026 Grums kommun 7 bidders 0 MSEK
  https://ted.europa.eu/en/notice/165243-2026/xml