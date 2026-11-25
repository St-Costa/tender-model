"""Following an eForms link to the award (synthetic notices, no network)."""

from tender_model.eforms_original import is_eforms_xml, resolve_award

UUID = "8101f7eb-848b-4fd8-a0d6-089fc39e1cf6"

NOTICES = {
    "1-2024": {"notice-type": "can-standard", "winner-name": {"deu": ["A GmbH"]}},
    "2-2025": {"notice-type": "can-modif", "modification-previous-notice-identifier": ["1-2024"]},
    "3-2025": {"notice-type": "can-modif", "modification-previous-notice-identifier": ["2-2025"]},
    "4-2024": {"notice-type": "cn-standard", "procedure-identifier": "p-one"},
    "5-2024": {"notice-type": "cn-standard", "procedure-identifier": "p-lots"},
    "6-2025": {
        "notice-type": "can-modif",
        "modification-previous-notice-identifier": [f"{UUID}-01"],
    },
    "7-2025": {
        "notice-type": "can-modif",
        "modification-previous-notice-identifier": ["1-2024", "9-2024"],
    },
}
NOTICES["10-2025"] = {
    "notice-type": "can-modif",
    "modification-previous-notice-identifier": ["10-2025"],
}
PROCS = {"p-one": ["1-2024"], "p-lots": ["1-2024", "8-2024"]}
UUIDS = {UUID: "1-2024"}


def resolve(pub):
    return resolve_award(pub, NOTICES, PROCS, UUIDS)


def test_award_is_itself():
    assert resolve("1-2024") == ("1-2024", "direct")


def test_padded_numbers_find_the_api_record():
    # Cached XML and bulk packs pad (000001-2024), the API does not.
    assert resolve("000001-2024") == ("1-2024", "direct")
    assert resolve("000004-2024") == ("1-2024", "via_procedure")


def test_modification_chain_is_followed():
    # Regression: an earlier modification was read as the award, so its
    # value (a change or a copy) became the "original value".
    assert resolve("3-2025") == ("1-2024", "via_modification")
    assert resolve("6-2025") == ("1-2024", "via_modification")


def test_contract_notice_goes_to_the_single_award_of_its_procedure():
    # Regression: contract notices were taken as awards with no winner.
    assert resolve("4-2024") == ("1-2024", "via_procedure")


def test_several_awards_or_disagreeing_links_stay_unattributed():
    assert resolve("5-2024") == (None, "several_awards_in_procedure")
    assert resolve("7-2025") == (None, "modification_link_unclear")
    assert resolve("missing-2024") == (None, "not_fetched")


def test_modification_citing_itself_is_a_cycle_not_a_long_chain():
    # Regression: 29 modifications give their own identifier as the
    # previous notice; they were reported as "chain too long".
    assert resolve("10-2025") == (None, "link_cycle")


def test_eforms_xml_is_told_apart_from_old_forms():
    assert is_eforms_xml(b'<?xml version="1.0"?><ContractAwardNotice xmlns="urn:x">')
    assert is_eforms_xml(b"<can:ContractNotice>")
    assert not is_eforms_xml(b'<TED_EXPORT><F03_2014 FORM="F03">')
