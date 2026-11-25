from tender_model.corrections import correction_leads, parse, recent_open, summarize, topics


def notice(pub, proc, buyer="Stadt Ahlen", code=None, docs=None, text=None):
    n = {"publication-number": pub, "procedure-identifier": proc, "buyer-name": {"deu": [buyer]}}
    if code:
        n["change-reason-code"] = code
    if docs is not None:
        n["change-procurement-documents"] = [docs]
    if text:
        n["change-description"] = {"deu": [text]}
    return n


def test_topics_read_the_buyers_text():
    assert topics("Im LV fehlte die letzte Seite") == ["bill of quantities"]
    assert topics("Die Einreichfrist wird verlängert") == ["deadline"]
    assert topics("Der Bauvertrag und die Pläne wurden überarbeitet") == [
        "contract terms",
        "drawings",
    ]
    assert topics("Aus vergaberechtlicher Sicht korrigiert") == []


def test_notice_without_procedure_is_skipped():
    assert parse({"publication-number": "1-2025"}) is None


def test_tender_counted_once_whatever_its_corrections():
    vs = [
        parse(notice("1-2025", "p1")),
        parse(notice("5-2025", "p1", code="cor-buy", docs=True, text="LV ergänzt")),
        parse(notice("9-2025", "p1", code="update-add", text="Frist verlängert")),
        parse(notice("2-2025", "p2")),
    ]
    s = summarize(vs, min_tenders=1)
    assert s["tenders"] == 2
    assert s["corrections"] == 2
    assert s["tenders_corrected"] == 1
    assert s["share_corrected"] == 0.5
    assert s["docs_changed"] == 1
    assert s["buyers"][0]["corrected"] == 1


def test_cancellations_and_esender_errors_are_not_corrections():
    vs = [
        parse(notice("1-2025", "p1")),
        parse(notice("2-2025", "p1", code="cancel")),
        parse(notice("3-2025", "p1", code="cor-esen")),
    ]
    assert summarize(vs, min_tenders=1)["tenders_corrected"] == 0


def test_buyer_is_the_first_notices_buyer_and_db_is_split():
    vs = [
        parse(notice("1-2025", "p1", buyer="DB InfraGO AG (Bukr 16)")),
        parse(notice("4-2025", "p1", buyer="Deutsche Bahn", code="cor-buy")),
        parse(notice("2-2025", "p2", buyer="Stadt Ahlen")),
    ]
    s = summarize(vs, min_tenders=1)
    assert {b["buyer"] for b in s["buyers"]} == {"db infrago ag", "stadt ahlen"}
    assert s["share_corrected_db"] == 1.0
    assert s["share_corrected_other"] == 0.0


def test_correction_without_its_original_in_the_period_is_left_out():
    vs = [
        parse(notice("1-2025", "p1")),
        parse(notice("2-2025", "p0", code="cor-buy")),  # p0 published in 2024
    ]
    s = summarize(vs, min_tenders=1)
    assert s["tenders"] == 1
    assert s["corrections"] == 0


def test_moved_deadline_alone_is_not_a_document_correction():
    moved = parse(notice("2-2025", "p1", code="cor-buy", text="Die Einreichfrist wird verlängert"))
    lv = parse(notice("3-2025", "p1", code="cor-buy", text="Im LV fehlte die letzte Seite"))
    flagged = parse(notice("4-2025", "p1", code="update-add", docs=True))
    assert not moved.is_document_correction
    assert lv.is_document_correction
    assert flagged.is_document_correction


def _open(pub, proc, date, deadline, text="LV geändert", buyer="Stadt Ahlen"):
    n = notice(pub, proc, buyer=buyer, code="cor-buy", text=text)
    n["publication-date"] = date + "+01:00"
    n["deadline-receipt-tender-date-lot"] = [deadline + "+01:00"]
    return parse(n)


def test_recent_open_keeps_open_tenders_corrected_recently():
    vs = [
        _open("10-2026", "a", "2026-11-18", "2026-12-10"),  # kept
        _open("11-2026", "b", "2026-11-18", "2026-11-20"),  # deadline passed
        _open("14-2026", "e", "2026-11-18", "2026-11-27"),  # due too soon to act
        _open("12-2026", "c", "2026-09-01", "2026-12-10"),  # correction too old
        _open("13-2026", "d", "2026-11-18", "2026-12-10", text="Frist verlängert"),
    ]
    out = recent_open(vs, as_of="2026-11-25")
    assert [t["pub"] for t in out["stadt ahlen"]] == ["10-2026"]
    assert out["stadt ahlen"][0]["topics"] == ["bill of quantities"]


def test_lead_classes():
    buyer_of = {"p1": "b1", "p2": "b1", "p3": "b2"}
    open_by_buyer = {"b2": [{"pub": "9-2026", "corrected": "2026-11-18", "deadline": "2026-12-10"}]}
    rows = correction_leads(
        wins={"hot": {"p1", "p3"}, "known": {"p1"}, "none": {"p2"}},
        buyer_of=buyer_of,
        doc_corrected={"p1"},
        buyers_won={"hot": {"b1", "b2"}, "known": {"b1"}, "none": {"b1"}, "now": {"b2"}},
        open_by_buyer=open_by_buyer,
    )
    cls = {r["key"]: r["class"] for r in rows}
    assert cls == {"hot": "hot", "known": "warm", "now": "warm"}  # "none" is cold, left out
    assert rows[0]["key"] == "hot"
