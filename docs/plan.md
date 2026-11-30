# Plan and scope

## Scope

**In:**

- Sweden: bid-win model, crowding model, bidding-chance model, lead classification (Hot / Warm / Cold), account list, briefs, weekly signal on newly published tenders
- Europe (seven countries): winner's discount against the number of bidders, bid dispersion by country, cost of losing bids on crowded tenders
- Germany: change orders linked to their contracts, and tender corrections while bidding is open, each ending in a lead classification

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
| Variant radar | Demo with contractor-level briefs | Done: modifications linked to their contracts, contractor and buyer tables, share modified against the share the buyers predict; became part 3 of the page, with its own lead classification |
| Lead classification | Not in the original plan | Done: Swedish leads classed Hot / Warm / Cold from the 1/n rule, the crowding forecast and the bidding chance; part 1 of the page |
| Tender corrections | Not in the original plan | Done: every version of German contract notices 2025–2026, corrections by buyer and topic, leads; part 4 of the page |
| Page | Static page refreshed weekly | Done |
| Crowding, richer models | Not in the original plan | Pre-registered (Test 3): Poisson and a model with buyer history, region and finer CPV do not beat the Test 1 model; the error floor shows at most ≈0.6 bidders of room |
| Bidding chance above 20% | Not in the original plan | Pre-registered (Test 4): merging the top cells halves the over-prediction on late 2026; forward test running, the page keeps the current table |
| Company filter | Regional and mid-size firms, national groups apart | Aligned with Brickanta's stated contractor customers: national groups back in as one account each, typical tender 50 MSEK+; property owners are not in TED |
| Company status | Exclude bankrupt and reorganising firms | Done with Bolagsverket's bulk file: five listed firms left out, three of them bankrupt |
| Case studies and introductions | Not in the original plan | Done: each Swedish lead gets a Brickanta case study to send (a direct competitor in TED, the same buyer, or the same type of work), anyone who can introduce (a customer it is a client of, an investor who works there) and an opening line. Only Brickanta's public customers and investors, so 17 of 42 case studies rest on a shared tender or buyer and three leads have an intro |

## Next

- Score the forward tests (first reading at 150 new awards): the win model (`forward_test.py`), the bidding-chance table (`propensity_forward.py`), and the stored crowding forecasts.
- Recover per-lot estimates from the XML, so recovered lots can enter the crowding model.
- German change orders: classify the free-text causes (step 9 of [change-orders/plan.md](change-orders/plan.md)).

## Open questions

- Swedish sources for the bid cost c by type of work (the one Swedish source is a 2015 interview study).
