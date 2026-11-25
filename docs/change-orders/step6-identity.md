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

## Review (24 Nov 2026)

The 29/29 check looked only at merges that happened, not at firms that
stayed split. Comparing each firm's change orders with its awards exposed
splits: Ed. Züblin's change orders sat under "Ed. Züblin AG, Albstadtweg 3,
70567 Stuttgart" and "Ed. Züblin Aktiengesellschaft"; "Hentschke Bau" and
"Hentschke Bau GmbH" were two firms. New rules, tested:

- the name ends at the first legal form; what follows (branch, address,
  town, description, cost centre) is dropped, unless it names another
  legal form (a joint bid such as "Köhler … KG - C. Schnorpfeil … KG");
- "Aktiengesellschaft" is AG; "NL"/"Zweigniederlassung" mark branches;
  "BIEGE" (Bietergemeinschaft) is a consortium;
- a spelling without a legal form joins the head's single classed
  spelling (742 merges in the award corpus); with two classes (STRABAG AG
  and STRABAG GmbH) it stays apart.

Check: of 30,282 published names, 1,845 change key. In the 25 groups with
the most spellings, 24 are one firm and one is a false merge (two firms
named "Weiss GmbH", one in road building, one in lifting technology); 29 of
30 random unclassed merges are clearly right, one uncertain (a generic
"Landschaftsgestaltung …" name). The false merge is a known cost of the
rule; neither firm appears in the outputs.
