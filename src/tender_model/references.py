"""Reference match: the Brickanta customer to cite to each lead, and why.

Construction software is sold on proof from a peer: a customer that does
similar work. Each lead gets the strongest reference its data supports, by
rule, strongest first:

- head_to_head: the lead bid for the same public tender as a Brickanta
  customer (TED lists every bidder in Sweden);
- customer_client: the lead is one of the contractors a customer works for,
  as the customer's own story says;
- same_work: the type of work (CPV) a customer does is, among those the
  lead does, the one with the most tenders, and at least MIN_WORK_SHARE
  of them.

Separately, `intro` names a Brickanta investor who works at the lead, a
path to a warm introduction rather than a reference.

Customers and investors are the public ones on brickanta.com: what they do
and what they use Brickanta for are quoted or closely paraphrased from their
customer stories, with the source on each entry. Sakofall (a 12-person
housing developer, not in TED and not a contractor) is left out.
"""

from __future__ import annotations

from dataclasses import dataclass

STORIES = "https://www.brickanta.com/customers/"
SEED = "https://www.brickanta.com/blog-posts/brickanta-seed-announcement"
TED_NOTICE = "https://ted.europa.eu/en/notice/-/detail/"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

# Rules in order of strength; the first that matches is the lead's reference.
RULES = ("head_to_head", "customer_client", "same_work")
# same_work needs that type of work in at least this share of the lead's tenders:
# below it the lead mostly does something else and the peer is not a peer.
MIN_WORK_SHARE = 0.25
TAG = {"head_to_head": "vs {c}", "customer_client": "{c} client", "same_work": "like {c}"}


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
        "winner": t["winner"],
        "url": TED_NOTICE + t["id"].split("#")[0],
    }


def opener(rule: str, c: Customer, lead: str, evidence: dict | None, hook: str | None) -> str:
    """One line to open a call or a message, built only from the facts above."""
    if rule == "head_to_head":
        when = month(evidence["date"])
        if evidence["won"]:
            line = f"You won {evidence['buyer']}'s tender ({when}) against {c.name}"
        else:
            line = f"You and {c.name} bid for the same {evidence['buyer']} tender ({when})"
        line += f"; {c.name} now uses Brickanta {c.uses}."
    elif rule == "customer_client":
        line = f"{c.name}, who {c.does} for contractors such as {lead}, uses Brickanta {c.uses}."
    else:
        line = f"{c.name}, who {c.does}, uses Brickanta {c.uses}."
    return f"{hook} {line}" if hook else line


def fact(rule: str, c: Customer, lead: str, evidence: dict | None, work: tuple | None) -> str:
    if rule == "head_to_head":
        who = "they won" if evidence["won"] else "neither won"
        return (
            f"Bid for the same {evidence['buyer']} tender as {c.name}"
            f" ({month(evidence['date'])}); {who}."
        )
    if rule == "customer_client":
        return f"{c.name} works for contractors such as {lead} (its customer story)."
    kind, bids, total = work
    return f"{bids} of their {total} tenders are {kind.lower()}, the work {c.name} does."


def match(
    firm: str,
    group: str,
    lead: str,
    work: list[str],
    tenders: list[dict],
    account=lambda f: f,
    hook: str | None = None,
    customers: tuple[Customer, ...] = CUSTOMERS,
    investors: tuple[Investor, ...] = INVESTORS,
) -> dict:
    """Reference and introduction for one lead.

    `firm` is the lead's account, `group` its group key, `lead` the short name
    used in sentences, `work` its (work type, bids) from most to fewest bids.
    Returns {"reference": ... or None, "others": [...], "intro": ... or None};
    the reference is the first match in RULES order. Within same_work the
    customer whose work comes first in the lead's list wins.
    """
    total = sum(n for _, n in work)
    rank = {w: i for i, (w, n) in enumerate(work) if n >= MIN_WORK_SHARE * total}
    found = []
    for rule in RULES:
        pool = customers
        if rule == "same_work":
            pool = sorted(
                (c for c in customers if any(w in rank for w in c.work)),
                key=lambda c: min(rank[w] for w in c.work if w in rank),
            )
        for c in pool:
            evidence, kind = None, None
            if rule == "head_to_head":
                evidence = head_to_head(firm, c, tenders, account) if c.ted_firms else None
                if not evidence:
                    continue
            elif rule == "customer_client":
                if group not in c.clients:
                    continue
            else:
                top = min((w for w in c.work if w in rank), key=rank.get)
                kind = (top, work[rank[top]][1], total)
            found.append(
                {
                    "rule": rule,
                    "customer": c.name,
                    "tag": TAG[rule].format(c=c.name),
                    "story": c.story,
                    "fact": fact(rule, c, lead, evidence, kind),
                    "url": evidence["url"] if evidence else c.story,
                    "opener": opener(rule, c, lead, evidence, hook),
                }
            )
    intro = next(
        (
            {"person": i.person, "role": i.role, "source": i.source}
            for i in investors
            if i.group == group
        ),
        None,
    )
    return {"reference": found[0] if found else None, "others": found[1:], "intro": intro}
