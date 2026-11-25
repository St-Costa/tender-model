from tender_model.corrections import parse, summarize, topics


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
