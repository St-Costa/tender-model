# af bygg väst

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 14, wins 2, expected 2.56.
- Bids with p < 20% (won): 9 (0).
- Avoidable cost (base c=0.6%, M=3%): 4.6 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 12772710, 'c=0.006,M=0.03': 4612306, 'c=0.004,M=0.04': 1588172}.
- Usually against: skanska sverige (8), floden byggnads (5), peab sverige (5), consto (5), kvarnverket (5).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 7, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 9, 'wins_lost': 0}, {'threshold': 0.3, 'bids_saved': 11, 'wins_lost': 0}, {'threshold': 0.5, 'bids_saved': 13, 'wins_lost': 1}].

## Low-probability tenders
- p=4% 283850-2025 Ale kommun 15 bidders 40 MSEK
  https://ted.europa.eu/en/notice/283850-2025/xml
- p=4% 277721-2025 Ale kommun 15 bidders 400 MSEK
  https://ted.europa.eu/en/notice/277721-2025/xml
- p=8% 433550-2025 Karlstads kommun 5 bidders 126 MSEK
  https://ted.europa.eu/en/notice/433550-2025/xml