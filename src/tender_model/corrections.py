"""Corrections to German construction tenders, published while bidding is open.

A correction is a new version of the contract notice with a change reason
code. One tender (procedure) can be corrected several times. Rules:

- a tender is one procedure identifier whose original notice is in the
  data (a correction to a tender published before the period would count
  it as corrected without its uncorrected peers); its buyer is the buyer
  of its first original notice;
- a correction is a version whose reason is a correction or an update by the
  buyer (CORRECTION_CODES); cancellations and errors of the publishing
  service are not corrections of the tender documents;
- what was corrected is read from the buyer's own text by keyword (TOPICS);
  one correction can touch several topics, and many carry no text.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from tender_model import ted_api as api
from tender_model.de_buyers import buyer_key, is_deutsche_bahn

CORRECTION_CODES = {"cor-buy", "update-add"}

# Order is the order shown on the page. Patterns run on lower-case text.
TOPICS = {
    "deadline": r"frist|termin|verlänger|verschoben|verschieb|submission|eröffnung",
    "bill of quantities": r"\blv\b|leistungsverzeichnis|\bposition|mengen",
    "contract terms": r"vertrag|\bbvb\b|\bzvb\b|\bevb\b|\bvob\b",
    "drawings": r"\bplan\b|\bpläne|planunterlagen|zeichnung",
    "bidder questions": r"bieterfrage|bieteranfrage|\bfragen?\b|antworten",
    "qualification": r"eignung|nachweis|referenz",
}


@dataclass(frozen=True)
class Version:
    pub: str
    procedure: str
    buyer: str
    code: str | None  # None: the original notice
    docs_changed: bool
    text: str

    @property
    def is_correction(self) -> bool:
        return self.code in CORRECTION_CODES


def parse(notice: dict) -> Version | None:
    proc = (api.vals(notice, "procedure-identifier") or [None])[0]
    if not proc:
        return None
    code = (api.vals(notice, "change-reason-code") or [None])[0]
    text = " ".join(
        str(t)
        for t in api.vals(notice, "change-description")
        + api.vals(notice, "change-reason-description")
    )
    return Version(
        pub=notice["publication-number"],
        procedure=proc,
        buyer=(api.vals(notice, "buyer-name") or [""])[0],
        code=code,
        docs_changed=True in api.vals(notice, "change-procurement-documents"),
        text=text.strip(),
    )


def topics(text: str) -> list[str]:
    s = text.lower()
    return [t for t, pat in TOPICS.items() if re.search(pat, s)]


def summarize(versions: list[Version], min_tenders: int = 20) -> dict:
    """Corrections per tender, per buyer and per topic."""
    buyer_of: dict[str, str] = {}
    names: dict[str, Counter] = {}
    for v in sorted(versions, key=lambda v: tuple(int(x) for x in v.pub.split("-")[::-1])):
        if v.code is None and v.procedure not in buyer_of:
            k = buyer_key(v.buyer)
            buyer_of[v.procedure] = k
            names.setdefault(k, Counter())[v.buyer] += 1
    corr = [v for v in versions if v.is_correction and v.procedure in buyer_of]
    corrected = {v.procedure for v in corr}
    with_text = [v for v in corr if v.text]
    topic_n = Counter(t for v in with_text for t in topics(v.text))

    tenders_b = Counter(buyer_of.values())
    corrected_b = Counter(buyer_of[p] for p in corrected)
    db = {k for k in tenders_b if is_deutsche_bahn(k)}

    def share(keys: set[str]) -> float:
        n = sum(tenders_b[k] for k in keys)
        return sum(corrected_b[k] for k in keys) / n if n else 0.0

    buyers = [
        {
            "buyer": k,
            "display": names[k].most_common(1)[0][0],
            "tenders": n,
            "corrected": corrected_b[k],
            "share": round(corrected_b[k] / n, 4),
        }
        for k, n in tenders_b.items()
        if n >= min_tenders
    ]
    buyers.sort(key=lambda b: (-b["share"], -b["tenders"]))
    return {
        "tenders": len(buyer_of),
        "corrections": len(corr),
        "tenders_corrected": len(corrected),
        "share_corrected": round(len(corrected) / len(buyer_of), 4) if buyer_of else 0.0,
        "share_corrected_db": round(share(db), 4),
        "share_corrected_other": round(share(set(tenders_b) - db), 4),
        "docs_changed": sum(v.docs_changed for v in corr),
        "with_text": len(with_text),
        "topics": [{"topic": t, "corrections": topic_n[t]} for t in TOPICS],
        "buyers_min_tenders": min_tenders,
        "buyers": buyers,
    }
