# Exploration scripts

Throwaway scripts from the data-feasibility check (23 Nov 2026). They produced the coverage tables and reference numbers in [docs/data/ted.md](../../docs/data/ted.md) and the preliminary result in [docs/model/README.md](../../docs/model/README.md). Not part of the package and not maintained: reusable logic is rewritten, with tests, in `src/tender_model/`.

- `fetch.py COUNTRY MAX OUT.json`: downloads 2025 construction award notices for one country (sequential, backoff on 429)
- `fill.py COUNTRIES...`: share of notices with each key field filled
- `example.py DATA_DIR`: one-hour bid-win model (firm strength only, MAP with a normal prior) on Swedish 2025 data, ranks firms by avoidable bid cost
- `ted-api-fields.txt`: the 1,830 field names accepted by the TED search API
