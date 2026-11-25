"""Client for the TED search API (Tenders Electronic Daily).

Etiquette (see docs/data/ted.md): sequential requests, 1.5 s pause between
pages, exponential backoff on HTTP 429. Raw responses are cached under
data/raw/ so analysis never re-downloads.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

API_URL = "https://api.ted.europa.eu/v3/notices/search"
PAGE_SIZE = 250
PAUSE_SECONDS = 1.5
MAX_ATTEMPTS = 8

# Fields needed by the pipeline. All names verified against
# scripts/exploration/ted-api-fields.txt (1,830 accepted names).
FIELDS = [
    "publication-number",
    "buyer-country",
    "notice-type",
    "procedure-type",
    "contract-nature",
    "classification-cpv",
    "received-submissions-type-code",
    "received-submissions-type-val",
    "tender-value",
    "tender-value-lowest",
    "tender-value-highest",
    "tender-value-cur",
    "estimated-value-lot",
    "estimated-value-proc",
    "result-value-lot",
    "result-value-notice",
    "winner-name",
    "winner-identifier",
    "winner-size",
    "winner-country",
    "organisation-name-tenderer",
    "organisation-identifier-tenderer",
    "tender-rank",
    "award-criterion-type-lot",
    "result-lot-identifier",
    "identifier-lot",
    "framework-agreement-lot",
    "buyer-name",
    "place-of-performance",
    "winner-decision-date",
    "modification-description",
    "modification-reason-description",
    "modification-justification",
    "modification-previous-notice-identifier",
]

AWARD_QUERY = (
    "classification-cpv=45* AND notice-type in (can-standard, can-social, can-desg)"
    " AND buyer-country={country} AND publication-date>={date_from} AND publication-date<={date_to}"
)
MODIF_QUERY = (
    "classification-cpv=45* AND notice-type=can-modif"
    " AND buyer-country={country} AND publication-date>={date_from} AND publication-date<={date_to}"
)


CN_QUERY = (
    "classification-cpv=45* AND notice-type in (cn-standard, cn-social, cn-desg)"
    " AND buyer-country={country} AND publication-date>={date_from} AND publication-date<={date_to}"
)
# Contract notices and their corrections (a correction is a new version of
# the notice with a change reason code; see scripts/fetch_deu_corrections.py).
CN_FIELDS = [
    "publication-number",
    "publication-date",
    "procedure-identifier",
    "buyer-name",
    "change-reason-code",
    "change-procurement-documents",
    "change-description",
    "change-reason-description",
]


# Awards linked to their procedure, for the winners of corrected tenders.
AWARD_PROC_FIELDS = [
    "publication-number",
    "procedure-identifier",
    "buyer-name",
    "winner-name",
    "winner-decision-date",
]
# Recent versions with the deadline and title, for tenders still open.
OPEN_FIELDS = CN_FIELDS + ["deadline-receipt-tender-date-lot", "title-proc"]


def build_cn_query(country: str, date_from: str, date_to: str) -> str:
    """Expert-syntax query for construction contract notices, every version."""
    return CN_QUERY.format(country=country, date_from=date_from, date_to=date_to)


def build_award_query(country: str, date_from: str, date_to: str) -> str:
    """Expert-syntax query for construction award notices (see docs/data/ted.md)."""
    return AWARD_QUERY.format(country=country, date_from=date_from, date_to=date_to)


def build_modif_query(country: str, date_from: str, date_to: str) -> str:
    """Expert-syntax query for construction contract modifications."""
    return MODIF_QUERY.format(country=country, date_from=date_from, date_to=date_to)


def vals(notice: dict, key: str) -> list:
    """Flatten a TED field to a list of values.

    Text fields arrive as dicts keyed by language ({"swe": [...]}), other
    fields as lists or scalars. Missing fields give [].
    """
    v = notice.get(key)
    if v is None:
        return []
    if isinstance(v, dict):
        out: list = []
        for lang_vals in v.values():
            if isinstance(lang_vals, list):
                out.extend(lang_vals)
            else:
                out.append(lang_vals)
        return out
    if isinstance(v, list):
        return v
    return [v]


def _post(body: dict) -> dict:
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    for attempt in range(MAX_ATTEMPTS):
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"TED API rate-limited after {MAX_ATTEMPTS} attempts")


def fetch_notices(
    query: str,
    out_path: str | Path,
    max_results: int,
    fields: list[str] | None = None,
    pause: float = PAUSE_SECONDS,
) -> int:
    """Download notices page by page (sequential) and cache them as JSON.

    Returns the number of notices written. Strips per-notice `links` to keep
    the cache small. Resumes pagination with ITERATION tokens.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    res: list[dict] = []
    token: str | None = None
    while len(res) < max_results:
        body: dict = {
            "query": query,
            "fields": fields or FIELDS,
            "limit": PAGE_SIZE,
            "paginationMode": "ITERATION",
        }
        if token:
            body["iterationNextToken"] = token
        data = _post(body)
        batch = data.get("notices", [])
        for n in batch:
            n.pop("links", None)
        res += batch
        token = data.get("iterationNextToken")
        if not batch or not token:
            break
        time.sleep(pause)
    res = res[:max_results]
    out_path.write_text(json.dumps(res))
    return len(res)


def load_raw(path: str | Path) -> list[dict]:
    return json.loads(Path(path).read_text())
