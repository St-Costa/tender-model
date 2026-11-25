"""The pipeline stops on the errors found in review."""

import pytest

from tender_model.change_checks import (
    PipelineCheckError,
    check_denominator,
    check_rows,
    check_share,
)


def ok_row(**kw):
    return {"mod": "1-2025", "status": "ok", "orig_pub": "2-2023", "contractor": "A GmbH"} | kw


def test_modification_forms_in_the_denominator_stop_the_pipeline():
    check_denominator([{"form": "F03"}, {"form": "F06"}])
    with pytest.raises(PipelineCheckError, match="F20"):
        check_denominator([{"form": "F03"}, {"form": "F20"}])


def test_rows_checks():
    check_rows([ok_row(growth_used=0.1)] * 4)
    with pytest.raises(PipelineCheckError, match="beyond the cap"):
        check_rows([ok_row(growth_used=3.5)])
    with pytest.raises(PipelineCheckError, match="without an original"):
        check_rows([ok_row(orig_pub=None)])
    with pytest.raises(PipelineCheckError, match="links reach"):
        check_rows([ok_row(), {"mod": "x", "status": "notice_no_award"}])


def test_share_checks():
    rows = [{"key": "a", "modified": 3, "awarded": 10}]
    check_share(rows, dropped=0)
    with pytest.raises(PipelineCheckError, match="outside"):
        check_share(rows, dropped=2)
    with pytest.raises(PipelineCheckError, match="modified of"):
        check_share([{"key": "a", "modified": 11, "awarded": 10}], dropped=0)
