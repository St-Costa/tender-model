# nåiden bygg

> Descriptive brief (in-sample fitted probs). The win model has no
> out-of-sample edge yet (see docs/model/results-1-2-3.md) and the
> bankruptcy gate is unchecked (see docs/data/company-status.md).
> Avoidable cost is a lower bound (TED covers above-threshold tenders only).

- Bids 23, wins 1, expected 2.6.
- Strength (hierarchical posterior): -0.34±0.85 (post.).
- Bids with p < 20% (won): 21 (1).
- Avoidable cost (base c=0.6%, M=3%): 60.4 MSEK.
- Sensitivity: {'c=0.01,M=0.02': 191277321, 'c=0.006,M=0.03': 60378142, 'c=0.004,M=0.04': 1839426}.
- Usually against: peab sverige (16), rekab entreprenad (15), ncc sverige (9), skanska sverige (7), nyab sverige (7).
- Selectivity: [{'threshold': 0.1, 'bids_saved': 12, 'wins_lost': 0}, {'threshold': 0.2, 'bids_saved': 21, 'wins_lost': 1}, {'threshold': 0.3, 'bids_saved': 21, 'wins_lost': 1}, {'threshold': 0.5, 'bids_saved': 23, 'wins_lost': 1}].

## Low-probability tenders
- p=4% 510057-2025 Fortifikationsverket 11 bidders 80 MSEK
  https://ted.europa.eu/en/notice/510057-2025/xml
- p=4% 510601-2025 Fortifikationsverket 11 bidders 80 MSEK
  https://ted.europa.eu/en/notice/510601-2025/xml
- p=5% 272867-2026 Bostaden i Umeå AB 6 bidders 114 MSEK
  https://ted.europa.eu/en/notice/272867-2026/xml