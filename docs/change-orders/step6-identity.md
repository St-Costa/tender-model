# Step 6: German company identity — precision check

No organisation number exists in pre-eForms awards, so identity is
(normalised head name, legal-form class); postcodes are attributes, not key
parts. Rules (`tender_model/de_identity.py`, tested):

- umlaut transliteration (Müller ~ Mueller), legal-form classes
  (GmbH vs AG vs KG vs SE stay apart — STRABAG AG and STRABAG GmbH do not merge),
  generic suffixes stripped (`Bauunternehmung`, `Niederlassung …` branches),
  consortia (ARGE, Bietergemeinschaft) kept as their own entity.

## Check

All 29 multi-spelling merges in the corpus reviewed by hand: 29/29 correct
(case, spacing, umlaut, branch-suffix and legal-form-precision variants,
e.g. `Max Bögl Stiftung & Co.KG` × 3 spellings, `OST BAU; …` spacing
variants). Single-token heads are distinctive firm names (strabag, spitzke,
lindner); no generic-word collisions found.

Deviations from the plan, with reason:

- Head-only key instead of name + postcode: postcodes fragment firms
  (Leonhard Weiss in 74589/73037/76316, Rail Power Systems in four cities —
  all office branches of one firm). Postcodes are kept as attributes.
- Ambiguity judged on normalised heads: one firm spelled two ways across
  lots of the same award is not ambiguous (e.g. `STRABAG AG` / `Strabag AG`).
- eForms winner VAT IDs (present in XML section 8) not used: names already
  merge at 100% checked precision; IDs would add a second download round.

Result: 720 companies from 6,464 usable modifications; 2,183 without a
single attributable contractor (multi-firm lots, unpublished winners),
reported as unattributed, never guessed.
