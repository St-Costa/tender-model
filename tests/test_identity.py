"""Company identity: spellings of one organisation number become one firm."""

from tender_model import db
from tender_model.tenders import canonical_org_id, normalize_name


def test_canonical_org_id_unifies_spellings():
    assert canonical_org_id("556613-4929") == "556613-4929"
    assert canonical_org_id("5566134929") == "556613-4929"
    assert canonical_org_id(" SE556613492901 ") == "556613-4929"
    assert canonical_org_id("DK87929116") == "DK87929116"
    assert canonical_org_id("") is None
    assert canonical_org_id(None) is None


def test_normalize_name_decodes_entities_and_apostrophes():
    assert normalize_name("Järfälla VA &amp; Byggentreprenad AB") == "järfälla va & byggentreprenad"
    assert normalize_name("Byggmästar´n i Skåne AB") == "byggmästarn i skåne"
    assert normalize_name("NCC Sverige AB (publ)") == "ncc sverige"


def _tender(pub, tenderers, winner):
    return {
        "publication_number": pub,
        "tenderers": tenderers,
        "winner": winner,
        "n_bidders": len(tenderers),
    }


def test_resolve_firms_merges_by_org_number(tmp_path):
    con = db.connect(tmp_path / "t.duckdb")
    db.insert_tender(
        con,
        _tender("1-2025", ["ncc sverige", "peab sverige"], "ncc sverige"),
        org_ids={"ncc sverige": "556613-4929", "peab sverige": "556099-9202"},
        raw_names={"ncc sverige": "NCC Sverige AB", "peab sverige": "Peab Sverige AB"},
    )
    db.insert_tender(
        con,
        _tender("2-2025", ["ncc construction sverige", "peab sverige"], "peab sverige"),
        org_ids={"ncc construction sverige": "5566134929", "peab sverige": "556099-9202"},
        raw_names={"ncc construction sverige": "NCC Construction Sverige AB"},
    )
    db.insert_tender(
        con,
        _tender("3-2025", ["ncc construction sverige", "skanska sverige"], "skanska sverige"),
    )
    stats = db.resolve_firms(con)
    firms = dict(con.execute("SELECT firm, display_name FROM firms").fetchall())
    assert set(firms) == {"ncc construction sverige", "peab sverige", "skanska sverige"}
    assert stats["firms"] == 3
    ncc = con.execute(
        "SELECT org_id, bids, wins FROM firms WHERE firm = 'ncc construction sverige'"
    ).fetchone()
    assert ncc == ("556613-4929", 3, 1)
    winner = con.execute("SELECT winner FROM tenders WHERE publication_number = '1-2025'")
    assert winner.fetchone()[0] == "ncc construction sverige"


def test_resolve_firms_merges_duplicate_bids_in_one_tender(tmp_path):
    con = db.connect(tmp_path / "t.duckdb")
    db.insert_tender(
        con,
        _tender("1-2025", ["hent sverige", "ssea", "peab sverige"], "ssea"),
        org_ids={"hent sverige": "559021-0794", "ssea": "559021-0794"},
    )
    db.insert_tender(
        con,
        _tender("2-2025", ["hent sverige", "skanska sverige"], "hent sverige"),
        org_ids={"hent sverige": "559021-0794"},
    )
    stats = db.resolve_firms(con)
    assert stats["merged_duplicate_bids"] == 1
    n, winner = con.execute(
        "SELECT n_bidders, winner FROM tenders WHERE publication_number = '1-2025'"
    ).fetchone()
    assert (n, winner) == (2, "hent sverige")


def test_resolve_firms_drops_tenders_left_with_one_bidder(tmp_path):
    con = db.connect(tmp_path / "t.duckdb")
    db.insert_tender(
        con,
        _tender("1-2025", ["a", "b"], "a"),
        org_ids={"a": "556000-0001", "b": "5560000001"},
    )
    stats = db.resolve_firms(con)
    assert stats["tenders_dropped"] == 1
    assert db.tender_counts(con)["tenders"] == 0


def test_resolve_firms_is_idempotent(tmp_path):
    con = db.connect(tmp_path / "t.duckdb")
    db.insert_tender(
        con,
        _tender("1-2025", ["x one", "y"], "x one"),
        org_ids={"x one": "556000-0001"},
    )
    db.insert_tender(con, _tender("2-2025", ["x two", "y"], "y"), org_ids={"x two": "5560000001"})
    first = db.resolve_firms(con)
    second = db.resolve_firms(con)
    assert first == second


def test_clean_display():
    assert db.clean_display("JSB CONSTRUCTION AB") == "JSB Construction AB"
    assert db.clean_display("Svevia AB (publ)") == "Svevia AB"
    assert db.clean_display("Järfälla VA &amp; Bygg AB") == "Järfälla VA & Bygg AB"
    assert db.clean_display("Peab Sverige AB") == "Peab Sverige AB"
    assert db.clean_display("HAGFORS KOMMUN") == "Hagfors kommun"
    assert db.clean_display("BYGG I DALARNA AB") == "Bygg i Dalarna AB"
