"""Reference match: rule order, evidence, thresholds, introductions."""

from tender_model.references import Customer, Investor, match

ROVER = Customer(
    name="Rover",
    story="https://example.org/rover",
    does="builds railways",
    uses="to read tenders",
    ted_firms=("rover sa",),
    work=("Roads, rail, pipelines",),
)
SPENTAB = Customer(
    name="Spentab",
    story="https://example.org/spentab",
    does="builds sports grounds",
    uses="to write bid/no-bid reports",
    clients=("peab",),
)
H2 = Customer(
    name="H2",
    story="https://example.org/h2",
    does="builds housing",
    uses="to buy",
    work=("Buildings",),
)
ALL = (ROVER, SPENTAB, H2)


def tender(tid, bidders, winner, decided="2025-04-03", buyer="Trafikverket"):
    return {
        "id": tid,
        "tenderers": bidders,
        "winner": winner,
        "decided": decided,
        "buyer_name": buyer,
    }


def run(firm="acme", group="acme", work=(("Buildings", 10),), tenders=(), **kw):
    return match(firm, group, "Acme", list(work), list(tenders), customers=ALL, **kw)


def test_head_to_head_beats_client_and_same_work():
    t = [tender("1-2025#LOT-1", ["peab sverige", "rover sa"], "other")]
    out = run("peab sverige", "peab", (("Roads, rail, pipelines", 9),), t)
    assert out["reference"]["rule"] == "head_to_head"
    assert [o["rule"] for o in out["others"]] == ["customer_client", "same_work"]
    assert out["reference"]["url"].endswith("/1-2025")


def test_head_to_head_uses_latest_shared_tender_and_says_who_won():
    t = [
        tender("1-2024", ["acme", "rover sa"], "rover sa", decided="2024-08-27"),
        tender("2-2025", ["acme", "rover sa"], "acme", decided="2025-04-03"),
        tender("3-2026", ["acme", "other"], "acme", decided="2026-01-01"),
    ]
    ref = run(tenders=t)["reference"]
    assert ref["url"].endswith("/2-2025")
    assert "they won" in ref["fact"]
    assert ref["opener"].startswith("You won Trafikverket's tender (Apr 2025) against Rover")


def test_customer_entity_counts_through_its_account():
    # A customer entity rolled up into another account is matched by that account.
    t = [tender("1-2025", ["acme", "rover group"], "acme")]
    out = run(tenders=t, account=lambda f: "rover group" if f == "rover sa" else f)
    assert out["reference"]["rule"] == "head_to_head"


def test_same_work_follows_the_leads_order_not_the_customers():
    work = (("General construction", 20), ("Buildings", 15), ("Roads, rail, pipelines", 12))
    ref = run(work=work)["reference"]
    assert ref["customer"] == "H2"
    assert ref["fact"].startswith("15 of their 47 tenders are buildings")


def test_same_work_needs_a_quarter_of_the_tenders():
    work = (("General construction", 20), ("Buildings", 3))
    assert run(work=work)["reference"] is None


def test_no_match_gives_no_reference():
    out = run(work=(("Installation", 10),))
    assert out == {"reference": None, "others": [], "intro": None}


def test_intro_by_group_and_independent_of_reference():
    inv = (Investor("A Person", "PM at Peab", "peab"),)
    out = run("peab sverige", "peab", (("Installation", 1),), investors=inv)
    assert out["intro"]["person"] == "A Person"
    assert out["reference"]["rule"] == "customer_client"
    assert "contractors such as Acme" in out["reference"]["opener"]


def test_hook_leads_the_opener():
    ref = run(hook="Congratulations on the X contract.")["reference"]
    assert ref["opener"].startswith("Congratulations on the X contract. H2, who builds housing")
