# Plan and scope

## Scope

**In:**

- Sweden: bid-win model, crowding model, account list, briefs, weekly signal on newly published tenders
- Europe (seven countries): winner's discount against the number of bidders, bid dispersion by country
- Germany (appendix): contract modifications by declared reason

**Out:** the UK (not in TED), losing bid prices (redacted), below-threshold tenders, bid pricing advice, likelihood-to-buy scoring (needs CRM outcomes).

**Rule:** nothing is presented as a finding unless it runs on real data and has been tested against a baseline. A model that does not beat its baseline is reported as such.

## What was built, and what changed on the way

| Step | Planned | Outcome |
|---|---|---|
| Data | Swedish awards with all bidders; European awards; German modifications | Done. Multi-lot notices recovered from the XML (+355 lots); company identity resolved by organisation number |
| Bid-win model | Must beat 1 in n out of sample (the gate) | **Did not.** Firm strength does not predict; reported as the main finding |
| Consequence | If the gate fails, Europe becomes the main part | Instead: the null itself gives a simpler rule (p ≈ 1/n), and the number of bidders becomes the thing to forecast |
| Crowding model | Not in the original plan | Pre-registered, tested on 2026, **passed** |
| Europe | Winner's discount vs ln n, dispersion by country | Done, with a robust estimator and a new data rule (copied estimates) |
| Decision and briefs | Account list ranked by avoidable bid cost | Done, from the 1/n rule rather than a fitted model |
| Variant radar | Demo with contractor-level briefs | Reduced to an appendix: only 1.3% of 2025 modifications link to 2025 awards |
| Page | Static page refreshed weekly | Done |
| Crowding, richer models | Not in the original plan | Pre-registered (Test 3): Poisson and a model with buyer history, region and finer CPV do not beat the Test 1 model; the error floor shows at most ≈0.6 bidders of room |
| Bidding chance above 20% | Not in the original plan | Pre-registered (Test 4): merging the top cells halves the over-prediction on late 2026; forward test running, the page keeps the current table |
| Company filter | Regional and mid-size firms, national groups apart | Aligned with Brickanta's stated contractor customers: national groups back in as one account each, typical tender 50 MSEK+; property owners are not in TED |
| Company status | Exclude bankrupt and reorganising firms | Done with Bolagsverket's bulk file: five listed firms left out, three of them bankrupt |

## Five-minute walkthrough

| Time | Content |
|---|---|
| 1:00 | Who wins: the scatter of wins against 1 in n, and the out-of-sample table. "The model tells us what not to model." |
| 1:30 | Crowding: the pre-registered test, the calibration chart, this week's tenders |
| 1:30 | Who to call: the account list and one brief, read as a call script: their own tenders, by number of bidders |
| 0:30 | Europe: the chart, and where the model does not explain everything |
| 0:30 | How it was kept honest: tests fixed in advance, forward test running |

## Next

- Score the forward tests (first reading at 150 new awards): the win model (`forward_test.py`), the bidding-chance table (`propensity_forward.py`), and the stored crowding forecasts.
- Change orders in Germany: full plan in [change-orders/plan.md](change-orders/plan.md).
- Recover per-lot estimates from the XML, so recovered lots can enter the crowding model.

## Open questions

- Swedish sources for the bid cost c by type of work (the one Swedish source is a 2015 interview study).
- Whether the value field of a modification notice is the change or the new contract total (step 0 of the change-order plan).
