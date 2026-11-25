"""From a modification's linked eForms notice to the contract award.

A modification links to "the previous notice", which in eForms is not always
the award (measured 24 Nov 2026 on 576 linked 2024-2025 originals: 85
contract notices, 93 earlier modifications, 1 prior information notice).
Rules, never guessing:

- award (can-standard/-social/-desg) -> itself;
- earlier modification (can-modif) -> follow its own previous-notice link,
  up to MAX_HOPS; links that disagree, or that point back to a notice
  already seen (29 modifications cite their own identifier) -> unattributed;
- contract or prior information notice -> the award notices of the same
  procedure (procedure-identifier); exactly one -> it, several (lots
  awarded separately) or none -> unattributed.
"""

from __future__ import annotations

import re

from tender_model.radar import prev_links
from tender_model.ted_api import vals

AWARD_TYPES = {"can-standard", "can-social", "can-desg"}
MAX_HOPS = 10

PUB = re.compile(r"^\d+-\d{4}$")
UUID = re.compile(
    r"^([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})(-\d+)?$",
    re.I,
)
EFORMS_ROOT = re.compile(
    rb"<(?:\w+:)?(ContractAwardNotice|ContractNotice|PriorInformationNotice)\b"
)


def api_form(pub: str) -> str:
    """The search API writes publication numbers unpadded (97-2024); cached
    XML files and bulk packs pad them (000097-2024)."""
    num, _, year = pub.partition("-")
    return f"{int(num)}-{year}" if num.isdigit() else pub


def is_eforms_xml(data: bytes) -> bool:
    """eForms XML (late October 2023 onwards) rather than the old TED forms."""
    return bool(EFORMS_ROOT.search(data[:5000]))


def notice_type(notice: dict) -> str | None:
    t = vals(notice, "notice-type")
    return t[0] if t else None


def link_targets(notice: dict, uuid_to_pub: dict[str, str | None]) -> set[str | None]:
    """Publication numbers a modification points back to (None = unresolved)."""
    out: set[str | None] = set()
    for link in prev_links(notice.get("modification-previous-notice-identifier")):
        if PUB.match(link):
            out.add(link)
        elif m := UUID.match(link):
            out.add(uuid_to_pub.get(m.group(1).lower()))
        else:
            out.add(None)
    return out


def resolve_award(
    pub: str,
    notices: dict[str, dict],
    proc_awards: dict[str, list[str]],
    uuid_to_pub: dict[str, str | None],
) -> tuple[str | None, str]:
    """(award publication number or None, route or reason)."""
    route = "direct"
    seen: set[str] = set()
    for _ in range(MAX_HOPS):
        pub = api_form(pub)
        if pub in seen:
            return None, "link_cycle"
        seen.add(pub)
        n = notices.get(pub)
        if n is None:
            return None, "not_fetched"
        kind = notice_type(n) or ""
        if kind in AWARD_TYPES:
            return pub, route
        if kind == "can-modif":
            targets = link_targets(n, uuid_to_pub)
            if len(targets) != 1 or None in targets:
                return None, "modification_link_unclear"
            pub = next(iter(targets))
            route = "via_modification"
            continue
        if kind.startswith(("cn-", "pin-")):
            proc = vals(n, "procedure-identifier")
            awards = proc_awards.get(proc[0], []) if proc else []
            if len(awards) == 1:
                return awards[0], "via_procedure"
            return None, "several_awards_in_procedure" if awards else "no_award_in_procedure"
        return None, f"other_type:{kind or 'missing'}"
    return None, "chain_too_long"
