"""Tests for the DuckDB store (tmp database, no network)."""

from tender_model import db


def test_insert_and_counts(tmp_path):
    con = db.connect(tmp_path / "test.duckdb")
    tender = {
        "publication_number": "1-2025",
        "buyer": "Trafikverket",
        "cpv": "45210000",
        "criterion": "price",
        "nuts": "SE11",
        "value": 10_000_000.0,
        "n_bidders": 2,
        "tenderers": ["peab sverige", "ncc sverige"],
        "winner": "peab sverige",
    }
    db.insert_tender(con, tender, org_ids={"peab sverige": "556000-0000"})
    counts = db.tender_counts(con)
    assert counts == {"tenders": 1, "bids": 2, "firms": 2}
    winners = con.execute("SELECT firm FROM bids WHERE is_winner").fetchall()
    assert winners == [("peab sverige",)]
    # Re-insert is idempotent (no duplicate bids).
    db.insert_tender(con, tender)
    assert db.tender_counts(con)["bids"] == 2
    con.close()
