"""Change-order lead table on the page (synthetic leads)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from page_change_orders import lead_rows  # noqa: E402


def _leads(expected: float, open_contracts: int) -> dict:
    row = {
        "display": "Example Bau GmbH",
        "class": "hot",
        "recent_changes": 10,
        "expected": expected,
        "open_contracts": open_contracts,
        "contracts": [],
    }
    return {
        "recent_year": "2026",
        "averages": {"recent_changes": 5, "likely_share": 0.09},
        "rows": [row],
    }


def test_open_contracts_share_is_not_written_as_a_rounded_count():
    # Regression: 10.4 expected changes on 26 contracts read "10/26 (40%)",
    # and 10/26 is 38%. The expected value is shown as a share only.
    html = lead_rows(_leads(10.4, 26))
    assert "26 open contracts" in html
    assert "40%</b> likely to change" in html
    assert "10/26" not in html


def test_one_open_contract_is_singular():
    assert "1 open contract ·" in lead_rows(_leads(0.45, 1))
