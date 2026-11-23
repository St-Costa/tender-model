# zengun

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 5, wins 2, expected 1.16.
- Strength (hierarchical posterior): +0.79±0.53 (post.).
- Bids with p < 20% (won): 1 (0).
- Avoidable cost (base c=0.6%, M=3%): 5.0 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 98179866, 'c=0.006,M=0.03': 5031485, 'c=0.004,M=0.04': 0}.
- Usually against: in3prenör (4), bygg dialog (3), skanska sverige (3), byggpartner i dalarna (2), ssea (2).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 0, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 1, 'wins_lost': 0}, {'threshold': 0.3, 'bids_saved': 5, 'wins_lost': 2}, {'threshold': 0.5, 'bids_saved': 5, 'wins_lost': 2}].

## Low-probability tenders
- p=19% 78881-2025 Stockholms Konstnärliga Högskola 6 bidders 15000 MSEK
  https://ted.europa.eu/en/notice/78881-2025/xml