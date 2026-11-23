# Company status gate (bankruptcy / restructuring)

Before listing a company, check it is not bankrupt or in restructuring.
Source chosen: **Bolagsverket valuable datasets (HVD)**, free of charge
since 3 Feb 2025 (EU High-Value Datasets decision), with SCB as liveness
cross-check and PoIT as human-readable evidence.

## Rule (to be wired before the account list)

- Match on organisation number only (`556xxx-xxxx`, normalise hyphen/
  whitespace). Name matching is not used for the gate.
- Exclude any account with an ongoing `KK-AVOMFO` (konkurs) or
  `FR-AVOMFO` (företagsrekonstruktion) in
  `PÅGÅENDE AVVECKLINGS- ELLER OMSTRUKTURERINGSFÖRFARANDE`, or deregistration
  for konkurs (`KKAV-AVORG` in `Avregistreringsorsak`), at list-freeze time.
- Record source, retrieval date and matched code per company.

## Sources

- **Primary: Bolagsverket HVD** — bulk files (weekly) + API (registration for
  credentials, no paid agreement). Covers all registered entities with the
  exact insolvency/restructuring codes above. Prefer the bulk file for the
  weekly batch (deterministic freeze) and the API for single-company
  re-checks. Cache raw responses under `data/raw/`.
- **Complement: SCB Allmänna företagsregistret API** (free since 26 Jun 2025,
  nightly updates) — `Verksam` / `Avregistrerad` flags as liveness
  cross-check only. SCB does not expose konkurs detail; "verksam" ≠ solvent.
- **Evidence: Post- och Inrikes Tidningar** (Bolagsverket gazette, weekday
  updates) — link the `konkursbeslut` hit next to the API flag for hand
  review. No public bulk/API; manual route only.
- **Not used:** EU IRI (manual only), OpenCorporates (share-alike friction +
  lag), GLEIF (LEI coverage only), UC/Retriever/Allabolag (paywalled).

## Declared limits (shown in briefs until wired)

1. Weekly Bolagsverket cadence + court-to-register lag: a very recent filing
   may be missed; re-check at outreach time via PoIT.
2. Register status ≠ credit picture (no payment defaults, ungranted
   applications, foreign proceedings).
3. Status at list-freeze time; verify exact Bolagsverket/SCB licence terms at
   build time (URLs change with site redesigns).

Until the gate is wired, briefs carry the explicit limit instead of a guess.
