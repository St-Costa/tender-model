"""Case studies and introductions: rule order, evidence, thresholds, opening line."""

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
NOBODY: tuple = ()


def tender(tid, bidders, winner, decided="2025-04-03", buyer="Trafikverket"):
    return {
        "id": tid,
        "tenderers": bidders,
        "winner": winner,
        "decided": decided,
        "buyer_name": buyer,
        "buyer": buyer.lower(),
    }


def run(firm="acme", group="acme", work=(("Buildings", 10),), tenders=(), **kw):
    kw.setdefault("investors", NOBODY)
    return match(firm, group, "Acme", list(work), list(tenders), customers=ALL, **kw)


def test_direct_competitor_beats_same_work():
    t = [tender("1-2025#LOT-1", ["acme", "rover sa"], "other")]
    out = run(work=(("Roads, rail, pipelines", 9),), tenders=t)
    assert out["case_study"]["rule"] == "head_to_head"
    assert [m["rule"] for m in out["other_case_studies"]] == ["same_work"]
    assert out["case_study"]["url"].endswith("/1-2025")


def test_direct_competitor_uses_latest_shared_tender_and_says_who_won():
    t = [
        tender("1-2024", ["acme", "rover sa"], "rover sa", decided="2024-08-27"),
        tender("2-2025", ["acme", "rover sa"], "acme", decided="2025-04-03"),
        tender("3-2026", ["acme", "other"], "acme", decided="2026-01-01"),
    ]
    out = run(tenders=t)
    assert out["case_study"]["url"].endswith("/2-2025")
    assert "they won" in out["case_study"]["fact"]
    assert out["opener"].startswith("You won Trafikverket's tender (Apr 2025) against Rover")


def test_customer_entity_counts_through_its_account():
    # A customer entity rolled up into another account is matched by that account.
    t = [tender("1-2025", ["acme", "rover group"], "acme")]
    out = run(tenders=t, account=lambda f: "rover group" if f == "rover sa" else f)
    assert out["case_study"]["rule"] == "head_to_head"


def test_same_work_follows_the_leads_order_not_the_customers():
    work = (("General construction", 20), ("Buildings", 15), ("Roads, rail, pipelines", 12))
    m = run(work=work)["case_study"]
    assert m["customer"] == "H2"
    assert m["fact"].startswith("15 of their 47 tenders are buildings")


def test_same_work_needs_a_quarter_of_the_tenders():
    assert run(work=(("General construction", 20), ("Buildings", 3)))["case_study"] is None


def test_no_match_gives_nothing():
    out = run(work=(("Installation", 10),))
    assert out == {"case_study": None, "other_case_studies": [], "intros": [], "opener": None}


def test_customer_and_investor_intros_by_group():
    inv = (Investor("A Person", "PM at Peab", "peab"),)
    out = run("peab sverige", "peab", (("Installation", 1),), investors=inv)
    assert [(w["kind"], w["via"]) for w in out["intros"]] == [
        ("customer", "Spentab"),
        ("investor", "A Person"),
    ]
    assert out["case_study"] is None
    spentab, person = out["intros"]
    assert spentab["role"] == "Brickanta customer"
    assert spentab["why"].startswith("Builds sports grounds for contractors such as Acme")
    assert "Spentab" not in spentab["why"]
    assert person["role"] == "Brickanta investor"
    assert person["why"].startswith("Listed with Acme in Brickanta's seed announcement")


def test_opening_line_comes_from_the_case_study_not_the_intro():
    out = run("peab sverige", "peab", (("Buildings", 10),))
    assert out["intros"][0]["via"] == "Spentab"
    assert out["opener"].startswith("H2, who builds housing")


def test_no_case_study_no_opening_line_even_with_an_intro():
    out = run("peab sverige", "peab", (("Installation", 10),))
    assert out["intros"] and out["opener"] is None


def test_hook_leads_the_opener():
    out = run(hook="Congratulations on the X contract.")
    assert out["opener"].startswith("Congratulations on the X contract. H2, who builds housing")


def test_same_buyer_sits_between_direct_competitor_and_same_work():
    t = [tender(f"{i}-2025", ["acme"], "acme", buyer="Trafikverket") for i in range(3)]
    t += [tender("9-2025", ["rover sa", "other"], "other", buyer="Trafikverket")]
    out = run(work=(("Buildings", 10),), tenders=t)
    assert out["case_study"]["rule"] == "same_buyer"
    assert out["case_study"]["fact"] == (
        "3 of their 3 tenders were for Trafikverket, which Rover also bid for (once)."
    )
    assert [m["rule"] for m in out["other_case_studies"]] == ["same_work"]


def test_same_buyer_needs_three_bids_for_that_buyer():
    t = [tender(f"{i}-2025", ["acme"], "acme", buyer="Trafikverket") for i in range(2)]
    t += [tender("9-2025", ["rover sa"], "rover sa", buyer="Trafikverket")]
    assert run(work=(("Installation", 10),), tenders=t)["case_study"] is None
