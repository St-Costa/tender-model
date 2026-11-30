"""Case studies and introductions: the customer story to send each lead, and who can introduce.

Construction software is sold on proof from a peer and on introductions.
Each lead gets two things, kept apart because they do different jobs:

- case study: the Brickanta customer whose story to send or name on the call,
  a peer that already uses Brickanta. The first rule that matches:
  - head_to_head: the lead bid for the same public tender as the customer
    (TED lists every bidder in Sweden): a direct competitor uses it;
  - same_buyer: the lead bid MIN_BUYER_BIDS+ times for a buyer the customer
    also bid for: they compete for the same public client;
  - same_work: the type of work (CPV) the customer does is, among those the
    lead does, the one with the most tenders, and at least MIN_WORK_SHARE
    of them.
- intros: people or firms with a working relationship to the lead, who can
  introduce Brickanta:
  - customer: a customer whose own story names the lead among the
    contractors it works for;
  - investor: a Brickanta investor who works at the lead.

Customers and investors are the public ones on brickanta.com: what they do
and what they use Brickanta for are quoted or closely paraphrased from their
customer stories and the seed announcement. Sakofall (a 12-person housing
developer, not in TED and not a contractor) is left out.
"""

from __future__ import annotations

from dataclasses import dataclass

STORIES = "https://www.brickanta.com/customers/"
SEED = "https://www.brickanta.com/blog-posts/brickanta-seed-announcement"
TED_NOTICE = "https://ted.europa.eu/en/notice/-/detail/"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

# Case-study rules in order of strength; the first that matches is the lead's case study.
CASE_STUDY_RULES = ("head_to_head", "same_buyer", "same_work")
# same_buyer needs the lead to bid for that buyer at least this often, so the
# buyer is a regular client of theirs and not a one-off.
MIN_BUYER_BIDS = 3
# same_work needs that type of work in at least this share of the lead's tenders:
# below it the lead mostly does something else and the peer is not a peer.
MIN_WORK_SHARE = 0.25


@dataclass(frozen=True)
class Customer:
    name: str
    story: str
    does: str  # what the customer builds, after "who"
    uses: str  # what it uses Brickanta for, after "uses Brickanta"
    ted_firms: tuple[str, ...] = ()  # normalised firm names in the bids table
    work: tuple[str, ...] = ()  # work types (build_accounts.WORK) it does
    clients: tuple[str, ...] = ()  # group keys (tenders.group_key) of contractors it works for


CUSTOMERS = (
    Customer(
        name="Rover",
        story=STORIES + "rover",
        does="builds ports, railways, roads and bridges on four continents",
        uses="from tender to quality assurance, to find every requirement and flag legal"
        " risks in the contract",
        ted_firms=("rover infraestructuras s.a",),
        work=("Roads, rail, pipelines", "Engineering structures", "Water works"),
    ),
    Customer(
        name="Spentab",
        story=STORIES + "spentab",
        does="builds football pitches, schoolyards and sports grounds",
        uses="to read every tender as it lands, write a bid/no-bid report and check the"
        " contract before signing",
        ted_firms=("sportbyggarna entreprenad spentab",),
        # "for municipalities, sports clubs and contractors such as Peab, NCC and Skanska"
        clients=("peab", "ncc", "skanska"),
    ),
    Customer(
        name="H2",
        story=STORIES + "h2",
        does="develops and builds housing across Sweden",
        uses="to create procurement packages from whole projects, following its own rules",
        work=("Buildings",),
    ),
)


@dataclass(frozen=True)
class Investor:
    person: str
    role: str  # as the seed announcement gives it
    group: str  # group key of the company the person works at
    source: str = SEED


INVESTORS = (Investor("Tobias Hedlund", "Hitachi factory project PM and Peab", "peab"),)


def month(iso: str | None) -> str:
    if not iso:
        return "date not given"
    y, m = iso[:7].split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def same_buyer(firm: str, customer: Customer, tenders: list[dict], account) -> dict | None:
    """The buyer the lead bid for most often among those the customer also bid for.

    None if the lead bid for no such buyer at least MIN_BUYER_BIDS times.
    """
    mine = {account(f) for f in customer.ted_firms}
    theirs: dict[str, int] = {}
    lead: dict[str, int] = {}
    names: dict[str, str] = {}
    for t in tenders:
        names.setdefault(t["buyer"], t["buyer_name"])
        if mine & set(t["tenderers"]):
            theirs[t["buyer"]] = theirs.get(t["buyer"], 0) + 1
        if firm in t["tenderers"]:
            lead[t["buyer"]] = lead.get(t["buyer"], 0) + 1
    shared = [(n, b) for b, n in lead.items() if b in theirs and n >= MIN_BUYER_BIDS]
    if not shared:
        return None
    n, b = max(shared)
    return {"buyer": names[b], "bids": n, "total": sum(lead.values()), "theirs": theirs[b]}


def head_to_head(firm: str, customer: Customer, tenders: list[dict], account) -> dict | None:
    """The latest tender the lead and the customer both bid for, or None.

    `account` maps a legal entity to its account (national groups rolled up),
    the same mapping the tenders' bidder lists already went through.
    """
    mine = {account(f) for f in customer.ted_firms}
    shared = [t for t in tenders if firm in t["tenderers"] and mine & set(t["tenderers"])]
    if not shared:
        return None
    t = max(shared, key=lambda r: (r["decided"] or "", r["id"]))
    return {
        "buyer": t["buyer_name"],
        "date": t["decided"],
        "won": t["winner"] == firm,
        "url": TED_NOTICE + t["id"].split("#")[0],
    }


def case_studies(
    firm: str, work: list[tuple[str, int]], tenders: list[dict], account, customers
) -> list[dict]:
    """Every customer the lead could be told about, strongest first."""
    total = sum(n for _, n in work)
    rank = {w: i for i, (w, n) in enumerate(work) if n >= MIN_WORK_SHARE * total}
    out = []
    for c in customers:
        ev = head_to_head(firm, c, tenders, account) if c.ted_firms else None
        if ev:
            who = "they won" if ev["won"] else "neither won"
            if ev["won"]:
                line = f"You won {ev['buyer']}'s tender ({month(ev['date'])}) against {c.name}"
            else:
                line = (
                    f"You and {c.name} bid for the same {ev['buyer']} tender ({month(ev['date'])})"
                )
            out.append(
                {
                    "rule": "head_to_head",
                    "customer": c.name,
                    "story": c.story,
                    "fact": f"Bid for the same {ev['buyer']} tender as {c.name}"
                    f" ({month(ev['date'])}); {who}.",
                    "url": ev["url"],
                    "line": f"{line}; {c.name} now uses Brickanta {c.uses}.",
                }
            )
    for c in customers:
        if not c.ted_firms or any(o["customer"] == c.name for o in out):
            continue
        ev = same_buyer(firm, c, tenders, account)
        if ev:
            times = {1: "once", 2: "twice"}.get(ev["theirs"], f"{ev['theirs']} times")
            out.append(
                {
                    "rule": "same_buyer",
                    "customer": c.name,
                    "story": c.story,
                    "fact": f"{ev['bids']} of their {ev['total']} tenders were for {ev['buyer']},"
                    f" which {c.name} also bid for ({times}).",
                    "url": c.story,
                    "line": f"{c.name}, who also bids for {ev['buyer']}, uses Brickanta {c.uses}.",
                }
            )
    same = sorted(
        (c for c in customers if any(w in rank for w in c.work)),
        key=lambda c: min(rank[w] for w in c.work if w in rank),
    )
    for c in same:
        top = min((w for w in c.work if w in rank), key=rank.get)
        out.append(
            {
                "rule": "same_work",
                "customer": c.name,
                "story": c.story,
                "fact": f"{work[rank[top]][1]} of their {total} tenders are {top.lower()},"
                f" the work {c.name} does.",
                "url": c.story,
                "line": f"{c.name}, who {c.does}, uses Brickanta {c.uses}.",
            }
        )
    return out


def intros(group: str, lead: str, customers, investors) -> list[dict]:
    """Customers and investors with a working relationship to the lead."""
    out = [
        {
            "kind": "customer",
            "via": c.name,
            "role": "Brickanta customer",
            # The only source is the customer's story on brickanta.com; no project
            # record (TED does not name subcontractors) confirms it.
            "why": f"{c.does[0].upper()}{c.does[1:]} for contractors such as {lead},"
            " according to its customer story on brickanta.com. Ask them to introduce you.",
            "url": c.story,
        }
        for c in customers
        if group in c.clients
    ]
    out += [
        {
            "kind": "investor",
            "via": i.person,
            "role": "Brickanta investor",
            # The seed announcement gives an affiliation, not a current job title.
            "why": f"Listed with {lead} in Brickanta's seed announcement: '{i.role}'."
            f" Ask them to introduce you inside {lead}.",
            "url": i.source,
        }
        for i in investors
        if i.group == group
    ]
    return out


def match(
    firm: str,
    group: str,
    lead: str,
    work: list[tuple[str, int]],
    tenders: list[dict],
    account=lambda f: f,
    hook: str | None = None,
    customers: tuple[Customer, ...] = CUSTOMERS,
    investors: tuple[Investor, ...] = INVESTORS,
) -> dict:
    """Case study, intros and an opening line for one lead.

    `firm` is the lead's account, `group` its group key, `lead` the short name
    used in sentences, `work` its (work type, bids) from most to fewest bids.
    The opening line comes from the case study: an introduction needs no opening
    line. `hook` (e.g. a recent win) goes first.
    """
    found = case_studies(firm, work, tenders, account, customers)
    intro = intros(group, lead, customers, investors)
    line = found[0]["line"] if found else None
    opener = f"{hook} {line}" if hook and line else line
    return {
        "case_study": found[0] if found else None,
        "other_case_studies": found[1:],
        "intros": intro,
        "opener": opener,
    }
