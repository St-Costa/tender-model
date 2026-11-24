# Step 0 spike: 50 German-linked originals (go / no-go)

Method: `scripts/exploration/change_orders_spike.py`, random seed 42, 50
publication numbers sampled from the 857 unique 2021–2023 links in
`data/raw/DEU-modif-2025.json`. XML cached in `data/raw/xml_de/`
(TED etiquette: sequential, 1.5 s pause). Naive first-50 sorted order was
rejected: it oversamples small (January) numbers, which are ~48% foreign —
a sampling artefact, not the corpus rate.

## Findings (random sample, n = 50)

| Check | Result |
|---|---|
| Forms | F03 award 18, F06 utilities award 20, F02 notice 8, F04 PIN 1, other 3 (placeholder `000000-2023` → 404; two tiny numbers redirecting to LT/PT notices) |
| German contracting authority | 45/50 (HU/LT/PT 3, placeholder/unparsed 2) |
| Awards (F03/F06/F12/F15) | 38/50 |
| Contractor found, of DE awards | **34/37 = 92% → PASS** (≥ 90% gate). 3× F06 DB awards publish no contractor (one tenders-only, two empty blocks) |
| Buyer match (original vs modification buyer) | 43/45 consistent; 1 group-level (FEI purchasing for DB Netz); 1 hard mismatch (EWN mod → Landkreis Oberhavel award, buyer data-entry error) |
| Tenders received present | 25/50 (awards with published counts; F06 often omits) |

Unsuccessful F03 lots (`PROCUREMENT_UNSUCCESSFUL`, 2 cases) correctly yield
no contractor and are not failures of the parser.

## Value semantics: the field mixes delta and level

45 modifications linked to 2025 eForms awards (both values from the search
API, no download needed):

- 16/45 with mod/original ratio 0.003–0.42 → the field is the **change**
  (e.g. five changes of €1.6k–€54k on a €584k contract; a new total would
  imply −58% to −99.7% shrinkage, absurd for additional works).
- 28/45 with ratio exactly 1.000 → the field is a **stale copy** of the
  original total. Proven by text: mod 165323-2025 reports
  "Gesamtauftragswert Netto nach Nachtragsvereinbarung: 21.640,40 Euro" in
  the description while the value field carries the original €18,533.50;
  mod 362404-2025 ("no changes in execution") also repeats the original.
- 1/45 with ratio 1.018 → plausibly the **new total**.

Same pattern in old-form pairs (small ratios = change; e.g. Stadt Essen
mod €57,060 on a €117,257 contract = +49% growth; equal values = copy).

## Decision: GO with two conditions

1. Steps 1–2 validate every link by buyer match; mismatched or foreign
   links are reported as unattributed, never guessed (already the plan's
   rule). Expected usable rate ≈ 90%.
2. Contract growth cannot use the value field directly. Step 5
   disambiguates by the ratio rule (exact copy → text amounts only;
   mod < original → change) against 20 hand-checked readable cases.
   Count-level outputs (modified contracts, mods per contract, cause mix)
   do not need values at all.

Measured link universe (24 Nov 2026): 1,511 unique publication numbers +
441 unique UUIDs (all with a `-01` lot suffix), not ~4,200. UUIDs resolve
via `notice-identifier = <uuid>` in the search API (the UUID is the earlier
notice's own identifier; an earlier draft of this record said
`procedure-identifier`, which is wrong).
