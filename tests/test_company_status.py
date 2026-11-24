"""Company status parsing from Bolagsverket's bulk file format."""

import zipfile

from tender_model import company_status as CS

HEAD = (
    "organisationsidentitet;namnskyddslopnummer;registreringsland;organisationsnamn;"
    "organisationsform;avregistreringsdatum;avregistreringsorsak;"
    "pagandeAvvecklingsEllerOmstruktureringsforfarande;registreringsdatum;"
    "verksamhetsbeskrivning;postadress"
)


def row(org, name, dereg_date="", dereg_reason="", ongoing=""):
    return (
        f'"{org}$ORGNR-IDORG";"1";"SE-LAND";"{name}$FORETAGSNAMN-ORGNAM$2000-01-01";'
        f'"AB-ORGFO";"{dereg_date}";"{dereg_reason}";"{ongoing}";"2000-01-01";"Bygg.";"x"'
    )


def test_parse_ongoing():
    assert CS.parse_ongoing("|KK-AVOMFO$2025-01-07|LI-AVOMFO$2026-03-18") == [
        ("KK", "2025-01-07"),
        ("LI", "2026-03-18"),
    ]
    assert CS.parse_ongoing("") == []


def test_status_labels_and_unknown_codes():
    active = CS.status_of("5560000001", "A AB", "", "", "")
    assert active.active and active.describe() == "active"
    bankrupt = CS.status_of(
        "5560000002", "B AB", "", "", "|LI-AVOMFO$2026-03-18|KK-AVOMFO$2026-03-24"
    )
    assert not bankrupt.active
    assert bankrupt.describe() == "bankruptcy since 2026-03-24"  # bankruptcy outranks liquidation
    gone = CS.status_of("5560000003", "C AB", "2025-03-18", "KKAV-AVORG", "")
    assert gone.describe() == "deregistered after bankruptcy since 2025-03-18"
    merged = CS.status_of("5560000004", "D AB", "2025-12-08", "FUAV-AVORG", "")
    assert not merged.active and merged.reason == "deregistered (FUAV)"
    pending = CS.status_of("5560000005", "E AB", "", "", "|FUOL-AVOMFO$2026-09-02")
    assert not pending.active and pending.reason == "ongoing procedure (FUOL)"


def test_lookup_streams_zip_and_prefers_not_active(tmp_path):
    lines = [
        HEAD,
        row("5560000001", "Active AB"),
        row("5560000002", "Two Names AB"),
        row("5560000002", "Two Names Old AB", ongoing="|KK-AVOMFO$2025-01-07"),
        row("5560000009", "Not Wanted AB", "2020-01-01", "KKAV-AVORG"),
    ]
    path = tmp_path / "bulk.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("bolagsverket_bulkfil.txt", "\n".join(lines))
    found = CS.lookup(path, {"556000-0001", "556000-0002", "556000-0003"})
    assert set(found) == {"556000-0001", "556000-0002"}
    assert found["556000-0001"].active
    assert found["556000-0002"].describe() == "bankruptcy since 2025-01-07"
