# Plan and scope

## Scope

**In:**

- Sweden: bid-win model, account list, account briefs, weekly signal on newly published tenders
- Europe (BE, ES, DE; NL and PL if data allows): winner's discount vs ln(n), dispersion map, top winners in the most dispersed segments
- Germany (demo): variant radar on contract modifications

**Out:** the UK (not in TED), losing bid prices, below-threshold tenders, bid pricing advice, likelihood-to-buy scoring (needs CRM outcomes).

**Rule:** nothing is presented as finished unless it runs on real data. Unfinished parts are called "demo" and say what is missing.

## Eight days

| Day | Work | Output | Check |
|---|---|---|---|
| 1 | **Data.** SE 2023-2026 awards with all bidders; BE/ES/DE/NL/PL awards (n tenders, lowest/highest, estimate, winner); DE 2025 contract modifications. Multi-lot notices from XML; companies linked by organisation number; clean tables in DuckDB | Clean dataset, repeatable download | Share of tenders with a complete bidder list; residual duplicate companies |
| 2 | **Bid-win model** (layers 1 + 3) with tender features, hierarchical prior, NumPyro | Win probability per bid, strength with interval | **Gate:** out of sample it must beat "1 in n" and the historical win rate |
| 3 | **Auction and Europe** (layers 2, 2b): ln(n) slope, s by country × work type, range-based dispersion, strength in % cost | Europe chart and dispersion map | The two estimates of s agree |
| 4 | **Participation** (layer 4): how many and who bid; ex-ante win probability; hook to newly published tenders | Weekly signal | Predicted participants on 2026 |
| 5 | **Decision and briefs** (layer 5): avoidable cost, selectivity curve, c/M sensitivity, usual competitors, bankruptcy filter | Account list + ~30 briefs | 3 briefs reviewed by hand |
| 6 | **Variant radar (demo):** modifications linked to awards and contractors, fixed cause taxonomy (LLM as classifier, hand-checked sample), contract growth by buyer and contractor | Table + 2 example briefs | LLM vs manual agreement on the sample |
| 7 | **Static page:** list, briefs, Europe chart, radar, signal of the week; weekly refresh | The thing that is shown | Runs unattended |
| 8 | Two-page technical note, five-minute walkthrough, rehearsal | Ready | Explained in five minutes to someone new |

If the day-2 gate fails, the European dispersion work (day 3) becomes the main part.

## Five-minute walkthrough

| Time | Content |
|---|---|
| 0:30 | The problem: what a wrong bid/no-bid decision costs, firm by firm, from public data |
| 3:00 | Sweden: the account list, one brief, the calibration plot |
| 1:00 | Europe: winner's discount vs ln(n) in 7 countries with the predicted curve |
| 0:30 | Variant radar: German change orders are public; first briefs |

## Open questions

- Sources for the range of c (bid preparation cost) and M (margin) in Swedish and European construction
- Source for company status (bankruptcy, reorganisation)
