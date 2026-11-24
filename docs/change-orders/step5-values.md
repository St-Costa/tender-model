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
