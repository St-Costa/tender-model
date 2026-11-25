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
  one correction can touch several topics, and many carry no text;
- a document correction changes what bidders must read again: the buyer
  flags the documents as changed, or the text names the bill of
  quantities, the contract, drawings or qualification (DOC_TOPICS). A
  deadline moved alone is not one.

Leads (correction_leads), the same classes as the change-order leads:
hot = won tenders whose documents were corrected (the problem is known to
them) and a buyer they won from has an open tender with a recent document
correction (the problem is on their desk now); warm = one of the two.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta

from tender_model import ted_api as api
from tender_model.de_buyers import buyer_key, is_deutsche_bahn

CORRECTION_CODES = {"cor-buy", "update-add"}
RECENT_DAYS = 30  # a correction this recent, on an open tender, is "now"
DAYS_LEFT = 5  # an open tender due sooner leaves no time to act on it
TOP_OPEN = 4  # open tenders listed per lead

# Order is the order shown on the page. Patterns run on lower-case text.
TOPICS = {
    "deadline": r"frist|termin|verlänger|verschoben|verschieb|submission|eröffnung",
    "bill of quantities": r"\blv\b|leistungsverzeichnis|\bposition|mengen",
    "contract terms": r"vertrag|\bbvb\b|\bzvb\b|\bevb\b|\bvob\b",
    "drawings": r"\bplan\b|\bpläne|planunterlagen|zeichnung",
    "bidder questions": r"bieterfrage|bieteranfrage|\bfragen?\b|antworten",
    "qualification": r"eignung|nachweis|referenz",
}
DOC_TOPICS = {"bill of quantities", "contract terms", "drawings", "qualification"}


@dataclass(frozen=True)
class Version:
    pub: str
    procedure: str
    buyer: str
    code: str | None  # None: the original notice
    docs_changed: bool
    text: str
    date: str = ""  # publication date, ISO
    deadline: str = ""  # earliest bid deadline of its lots, ISO
    title: str = ""

    @property
    def is_correction(self) -> bool:
        return self.code in CORRECTION_CODES

    @property
    def is_document_correction(self) -> bool:
        return self.is_correction and (
            self.docs_changed or bool(DOC_TOPICS & set(topics(self.text)))
        )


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
        date=str((api.vals(notice, "publication-date") or [""])[0])[:10],
        deadline=min(
            (str(d)[:10] for d in api.vals(notice, "deadline-receipt-tender-date-lot")), default=""
        ),
        title=str((api.vals(notice, "title-proc") or [""])[0]),
    )


def topics(text: str) -> list[str]:
    s = text.lower()
    return [t for t, pat in TOPICS.items() if re.search(pat, s)]


def tender_buyers(versions: list[Version]) -> tuple[dict[str, str], dict[str, Counter]]:
    """Tenders in the data (procedure -> buyer key, from the first original
    notice) and each buyer's published spellings."""
    buyer_of: dict[str, str] = {}
    names: dict[str, Counter] = {}
    for v in sorted(versions, key=lambda v: tuple(int(x) for x in v.pub.split("-")[::-1])):
        if v.code is None and v.procedure not in buyer_of:
            k = buyer_key(v.buyer)
            buyer_of[v.procedure] = k
            names.setdefault(k, Counter())[v.buyer] += 1
    return buyer_of, names


def summarize(versions: list[Version], min_tenders: int = 20) -> dict:
    """Corrections per tender, per buyer and per topic."""
    buyer_of, names = tender_buyers(versions)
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


def lead_class(won_corrected: int, open_now: int) -> str:
    known, now = won_corrected > 0, open_now > 0
    if known and now:
        return "hot"
    if known or now:
        return "warm"
    return "cold"


def recent_open(versions: list[Version], as_of: str, days: int = RECENT_DAYS) -> dict:
    """Open tenders (due at least DAYS_LEFT days after as_of) with a
    document correction in the last `days`, per buyer key: the latest such
    correction of each tender, most recent first."""
    since = (date.fromisoformat(as_of) - timedelta(days=days)).isoformat()
    due_after = (date.fromisoformat(as_of) + timedelta(days=DAYS_LEFT)).isoformat()
    latest: dict[str, Version] = {}
    for v in versions:
        if not (v.is_document_correction and v.date >= since and v.deadline >= due_after):
            continue
        if v.procedure not in latest or v.date > latest[v.procedure].date:
            latest[v.procedure] = v
    out: dict[str, list[dict]] = {}
    for v in latest.values():
        out.setdefault(buyer_key(v.buyer), []).append(
            {
                "pub": v.pub,
                "buyer": v.buyer,
                "title": v.title,
                "corrected": v.date,
                "deadline": v.deadline,
                "topics": [t for t in topics(v.text) if t in DOC_TOPICS],
            }
        )
    for tenders in out.values():
        tenders.sort(key=lambda t: t["corrected"], reverse=True)
    return out


def correction_leads(
    wins: dict[str, set[str]],
    buyer_of: dict[str, str],
    doc_corrected: set[str],
    buyers_won: dict[str, set[str]],
    open_by_buyer: dict[str, list[dict]],
) -> list[dict]:
    """One row per contractor: tenders won (with their notice in the data),
    how many of them had a document correction, and open tenders of the
    buyers it won from that were corrected recently.

    wins: firm -> procedures won; buyer_of: procedure -> buyer key (tenders
    in the data); buyers_won: firm -> buyer keys of every award."""
    rows = []
    for firm in set(wins) | set(buyers_won):
        won = {p for p in wins.get(firm, ()) if p in buyer_of}
        won_corr = len(won & doc_corrected)
        open_now = [t for b in sorted(buyers_won.get(firm, ())) for t in open_by_buyer.get(b, [])]
        open_now.sort(key=lambda t: t["corrected"], reverse=True)
        cls = lead_class(won_corr, len(open_now))
        if cls == "cold":
            continue
        rows.append(
            {
                "key": firm,
                "won": len(won),
                "won_corrected": won_corr,
                "open_now": len(open_now),
                "class": cls,
                "open": open_now[:TOP_OPEN],
            }
        )
    order = {"hot": 0, "warm": 1}
    rows.sort(key=lambda r: (order[r["class"]], -r["won_corrected"], -r["open_now"]))
    return rows
