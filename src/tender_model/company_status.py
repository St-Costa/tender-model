"""Company status from Bolagsverket's bulk file (high-value datasets).

The file (`bolagsverket_bulkfil.txt` inside a zip, free, no registration) has
one row per company name, semicolon-separated, with these columns used here:

- organisationsidentitet: "<10 digits>$ORGNR-IDORG"
- avregistreringsdatum, avregistreringsorsak: deregistration date and reason
  code, e.g. "KKAV-AVORG"
- pagandeAvvecklingsEllerOmstruktureringsforfarande: ongoing procedures,
  "|<CODE>-AVOMFO$<date>" repeated, e.g. "|KK-AVOMFO$2025-01-07"

Only codes whose meaning is certain get a label (KK konkurs = bankruptcy,
LI likvidation = liquidation, FR företagsrekonstruktion = reorganisation).
Any other deregistration or ongoing procedure is still "not active", shown
with its raw code. A company is listed only if it is active.
"""

from __future__ import annotations

import csv
import io
import zipfile
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

LABELS = {
    "KK": "bankruptcy",
    "KKAV": "deregistered after bankruptcy",
    "LI": "liquidation",
    "LIAV": "deregistered after liquidation",
    "FR": "company reorganisation",
}


@dataclass(frozen=True)
class Status:
    org_id: str  # NNNNNN-NNNN
    name: str
    active: bool
    reason: str  # "" when active; label or raw code otherwise
    since: str | None

    def describe(self) -> str:
        if self.active:
            return "active"
        return f"{self.reason} since {self.since}" if self.since else self.reason


def _code(raw: str, suffix: str) -> str:
    return raw.removesuffix(suffix)


def parse_ongoing(field: str) -> list[tuple[str, str | None]]:
    """ "|KK-AVOMFO$2025-01-07|LI-AVOMFO$2026-03-18" -> [("KK", ...), ("LI", ...)]."""
    out = []
    for part in field.split("|"):
        if not part:
            continue
        code, _, date = part.partition("$")
        out.append((_code(code, "-AVOMFO"), date or None))
    return out


def status_of(org10: str, name: str, dereg_date: str, dereg_reason: str, ongoing: str) -> Status:
    org_id = f"{org10[:6]}-{org10[6:]}"
    procedures = parse_ongoing(ongoing)
    if dereg_date or dereg_reason:
        code = _code(dereg_reason, "-AVORG")
        return Status(org_id, name, False, LABELS.get(code, f"deregistered ({code})"), dereg_date)
    if procedures:
        # The most serious first: bankruptcy, then reorganisation, then the rest.
        order = {"KK": 0, "FR": 1, "LI": 2}
        code, date = sorted(procedures, key=lambda p: order.get(p[0], 9))[0]
        return Status(org_id, name, False, LABELS.get(code, f"ongoing procedure ({code})"), date)
    return Status(org_id, name, True, "", None)


def read_rows(lines: Iterable[str]) -> Iterator[Status]:
    reader = csv.reader(lines, delimiter=";")
    head = next(reader)
    col = {c: i for i, c in enumerate(head)}
    for row in reader:
        org10 = row[col["organisationsidentitet"]].split("$")[0]
        if len(org10) != 10 or not org10.isdigit():
            continue
        yield status_of(
            org10,
            row[col["organisationsnamn"]].split("$")[0],
            row[col["avregistreringsdatum"]],
            row[col["avregistreringsorsak"]],
            row[col["pagandeAvvecklingsEllerOmstruktureringsforfarande"]],
        )


def lookup(zip_path: Path, org_ids: set[str]) -> dict[str, Status]:
    """Status for the given organisation numbers (NNNNNN-NNNN), streamed from the zip.

    A company can have several rows (one per protected name); any row that
    says "not active" wins.
    """
    wanted = {o.replace("-", "") for o in org_ids}
    found: dict[str, Status] = {}
    with zipfile.ZipFile(zip_path) as zf:
        member = next(n for n in zf.namelist() if n.endswith(".txt"))
        with zf.open(member) as fh:
            lines = io.TextIOWrapper(fh, encoding="utf-8")
            for s in read_rows(lines):
                if s.org_id.replace("-", "") not in wanted:
                    continue
                prev = found.get(s.org_id)
                if prev is None or (prev.active and not s.active):
                    found[s.org_id] = s
    return found
