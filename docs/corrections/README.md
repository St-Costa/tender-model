# Tender corrections (Germany)

Part 4 of the page: which German buyers correct their construction tenders
while bidding is open, and what the corrections change.

## What it measures

While a tender is open, the buyer can publish a new version of the contract
notice with a change reason code: a missing page of the bill of quantities, a
revised contract, a later deadline. Every bidder then has to find the change
and redo part of its work. A buyer that corrects many of its tenders writes
tender documents where reading early and carefully pays off.

Per buyer: the share of its tenders with at least one correction. Per
correction: the topics its text mentions. The buyers with the most change
orders after signing (Part 3) are checked against the average share.

## Rules (`src/tender_model/corrections.py`, tested in `tests/test_corrections.py`)

- One tender = one procedure identifier; its buyer is the buyer of its first
  notice, keyed with `de_buyers.buyer_key` as in the change-order section.
- A correction is a version with reason code `cor-buy` (correction by the
  buyer) or `update-add` (update by the buyer). Cancellations and errors of
  the publishing service (`cor-esen`) are not counted.
- Topics are read from the buyer's text by German keywords; a correction can
  mention several topics, and many carry no text (they still count as
  corrections, without a topic).
- Buyers are charted with at least 20 tenders.

## How to run

```bash
uv run python scripts/fetch_deu_corrections.py   # → data/raw/DEU-cn-{2025,2026}.json
uv run python scripts/build_corrections.py       # → docs/output/corrections.json
uv run python scripts/build_page.py
```

## Limits

- Germany only: Swedish buyers publish few corrections on TED; their document
  corrections stay on the tendering platforms.
- Keyword topics are a first reading of the text, not a classification
  checked by hand.
- A buyer that corrects often may also simply be more transparent about
  changes; the share says how often documents change, not why.
