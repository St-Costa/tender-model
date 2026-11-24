# Step 5: value of a modification — 20 hand-checks

Method: `scripts/exploration/change_orders_handcheck.py` (seed 11) sampled
8 change + 6 copy + 2 new_total + 4 unknown from parsed rows; each checked
against the readable rendering (`…/notice/{id}/html`, section 7).

## Verdicts

| # | mod → orig | rule | page says | verdict |
|---|---|---|---|---|
| 1 | 471078-2025 → 413005-2017 | change 11,127.01 | "Der Wert dieser Auftragsänderung beträgt 11.127,01 Euro netto" (before 6,676,729.71, after 6,687,856.71) | **correct, exact to the cent** |
| 2–8 | 7 × mod << orig | change | additional works described, no totals stated | correct reading (a new total would imply −40% to −99.9% shrinkage) |
| 9, 10, 13, 14 | 4 × mod = orig | copy | additional works, no amounts in text | correct: field carries no price information |
| 11 | 291889-2025 | copy 4,940,715.0 | change 13,180.20; before 5,825,390.76; after 5,838,570.96 | correct (copy); true growth 0.23% recoverable from text only |
| 12 | 164253-2025 | copy 290,440.41 | "Neuer Gesamtauftragswert … nach Nachtragsvereinbarung: 319.983,96" | correct (copy); true growth +10.1% from text only |
| 15, 16 | 219476-2025; 137021-2025 | new_total (+24%; +21%) | amendments described, no amounts stated | supported (as change they would be +124%/+121% on small works) but not provable from text |
| 17–20 | 4 × unknown | unknown | DB cases without amounts; one long description without amounts | correct: no growth computable without text mining |

## Rules confirmed

- `mod_value < orig_value` → the change (delta); growth = change / original.
- `mod_value == orig_value` → stale re-entry of the contract value; no
  growth from the field (text may state it, cases 11–12).
- `orig < mod <= 1.5 × orig` → new total (43/6,464); growth = (mod − orig) / orig.
  Kept with the caveat that lot ambiguity can mimic it (case 11 shows the
  original value itself may be a different lot's figure in multi-lot awards).
- Otherwise (`unknown`, 5,458/6,562 ok rows) no growth is reported. The two
  dominant causes: pre-eForms DB utilities awards (F06) publish no values in
  XML, and two thirds of modification tender-values are placeholders (0/0.01).

Growth figures therefore cover the delta/new-total subset (802/6,464 usable
rows with both values real) and are labelled as such wherever shown.

## Text-mined growth (+47 rows)

Only 195/6,464 descriptions state any Euro amount (DB texts describe works
without prices — a structural ceiling). `tender_model/de_amounts.py`
extracts amounts with the nearest preceding keyword (`Wert dieser
Auftragsänderung` → change; `Gesamtauftragswert nach …` → new total;
`… vor …` → before total) and computes growth as change/original or
(new − before)/before. Unit-tested on synthetic snippets; 7/7 sampled
text-only rows read correctly against the pages, three with triple
internal consistency (change = new − before to the cent, e.g. 519620-2025:
277,439.56 = 931,479.56 − 654,040.00). One caution kept: the denominator
may be another lot's value in multi-lot awards (case 485034-2025:
"ca. 100.000 €" change on a €48k field value), so text growths carry the
same lot-ambiguity note as field growths.

## Review (24 Nov 2026)

Two weaknesses of the rules above, fixed in `tender_model/change_value.py`:

- A ratio above 1.5 was read as a change (growths up to +351%), and a copy
  off by a rounding of cents (1,631,312.99 on 1,631,317.00) as a +99.9998%
  change. Now: copy within a relative tolerance of 1e-5; change only up to
  50% of the original, new total only up to +50% (the legal cap per
  modification, § 132 GWB); anything else is `implausible` (61 rows) and
  carries no growth.
- Field and text growth were both added to the medians when a row had
  both (38 rows). Now one figure per modification: the amount stated in
  words, else the field, each within ±50%.

Result on 2025 alone: 791 modifications with a growth figure (78 from the
text), median 1.5%.

Old-form modifications (F20, 2022–2023) state the total before and after
each modification; growth = (after − before) / before, within the same ±50%
cap, and preferred over text amounts. With them the figures cover
2022–2025 (see `growth` in `docs/output/change_orders.json`).
