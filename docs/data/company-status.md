# Company status gate (bankruptcy, reorganisation, liquidation)

A company that is bankrupt, in reorganisation, in liquidation or deregistered
is never put on the account list. It is reported apart on the page, with the
reason and the date.

## Source

Bolagsverket's bulk file of high-value datasets ("värdefulla datamängder"):
free, no registration, updated weekly. Download it by hand from
[Bolagsverket's page on high-value datasets](https://bolagsverket.se/apierochoppnadata/hamtaforetagsinformation/vardefulladatamangder.5294.html)
and save it as `data/raw/registry/bolagsverket_bulkfil.zip` (≈ 250 MB, one
semicolon-separated text file of ≈ 1 GB, one row per company name). The date
of the text file inside the zip is the status date shown on the page.

The free API for the same data needs a request to Bolagsverket; the bulk file
does not, so the pipeline uses the file.

SCB's bulk file of the business register (`scb_bulkfil.zip`, same page) has
statistical status and sector per organisation number. It is not used yet;
it could cross-check activity.

## Fields used

| Column | Example | Meaning |
|---|---|---|
| `organisationsidentitet` | `5566216908$ORGNR-IDORG` | Organisation number |
| `avregistreringsdatum`, `avregistreringsorsak` | `2025-03-18`, `KKAV-AVORG` | Deregistered, and why |
| `pagandeAvvecklingsEllerOmstruktureringsforfarande` | `\|KK-AVOMFO$2025-01-07` | Ongoing procedures, with start date |

Codes with a certain meaning get a label: `KK` bankruptcy (konkurs), `LI`
liquidation (likvidation), `FR` company reorganisation (företagsrekonstruktion),
`KKAV` / `LIAV` deregistered after bankruptcy / liquidation. Any other code
(for example `FUAV`, `FUOL`) still makes the company "not active" and is
shown raw: the gate errs on the side of leaving a company out.

## Rule

- Match on organisation number only, never on name.
- Not active = any deregistration or any ongoing procedure.
- Companies without a Swedish organisation number (mostly foreign) are
  "unknown"; they stay in the data and their brief says so.

Code: `src/tender_model/company_status.py` (tested),
`scripts/company_status.py` (writes table `company_status`).

## Result on the file of 23 Nov 2026

Of 1,320 companies, 1,167 active, 78 not active, 75 unknown. Five companies
that would have been on the account list are left out: three bankruptcies,
one deregistered after bankruptcy, one with an ongoing procedure.

## Limits

- Weekly file and court-to-register delay: a very recent bankruptcy can be
  missed. Check again before contacting a company.
- Register status is not a credit picture (payment defaults are not in it).
