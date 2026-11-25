"""One bid-cost range on the page: the lead list and the EU estimate agree."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_call_list as CL  # noqa: E402
from build_page import bid_cost_range  # noqa: E402

from tender_model import decision as D  # noqa: E402


def test_lead_list_uses_the_eu_scenario_range():
    # Regression: the lead list used 0.5-1% while the EU section used the
    # scenarios (0.4-1%) and the base case 0.6%: three ranges on one page.
    assert (CL.LOW_RATE, CL.HIGH_RATE) == (D.OPTIMISTIC.c, D.CONSERVATIVE.c)
    assert CL.LOW_RATE <= D.BASE.c <= CL.HIGH_RATE


def test_range_text():
    assert bid_cost_range({"bid_cost_low": 0.004, "bid_cost_high": 0.01}) == "0.4-1%"
