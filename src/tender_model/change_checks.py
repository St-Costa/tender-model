"""Invariants of the change-order pipeline: stop instead of writing numbers
that cannot be right. Each check matches an error found in the 24 Nov 2026
review (see docs/change-orders/plan.md, Review).
"""

from __future__ import annotations

from tender_model.change_value import MAX_GROWTH
from tender_model.old_award import AWARD_FORMS

MIN_LINKED = 0.75  # share of links that must reach an award (or an F20 contractor)
MAX_OUTSIDE = 0.01  # modified contracts allowed outside the firm's own awards


class PipelineCheckError(RuntimeError):
    """A pipeline invariant failed; the output would be wrong."""


def check_denominator(awards: list[dict]) -> None:
    """Only award notices count as awards (F20 modifications once did)."""
    bad = sorted({a.get("form") for a in awards} - AWARD_FORMS)
    if bad:
        raise PipelineCheckError(f"non-award forms in the denominator: {bad}")


def check_rows(rows: list[dict]) -> None:
    """Parsed modification rows: enough linked, consistent, growth capped."""
    if not rows:
        raise PipelineCheckError("no modification rows")
    ok = [r for r in rows if r.get("status") == "ok"]
    if len(ok) / len(rows) < MIN_LINKED:
        raise PipelineCheckError(f"only {len(ok)} of {len(rows)} links reach a contract")
    for r in ok:
        if not r.get("orig_pub"):
            raise PipelineCheckError(f"{r['mod']}: linked without an original")
        if r.get("contractor") and r.get("contractor_ambiguous"):
            raise PipelineCheckError(f"{r['mod']}: one contractor named but ambiguous")
        g = r.get("growth_used")
        if g is not None and abs(g) > MAX_GROWTH:
            raise PipelineCheckError(f"{r['mod']}: growth {g:.2f} beyond the cap")


def check_share(rows: list[dict], dropped: int) -> None:
    """Numerator inside the denominator, shares within [0, 1]."""
    modified = sum(r["modified"] for r in rows)
    if modified == 0:
        raise PipelineCheckError("no modified contract in the denominator")
    if dropped > MAX_OUTSIDE * (modified + dropped):
        raise PipelineCheckError(
            f"{dropped} modified contracts outside their firm's awards (of {modified + dropped})"
        )
    for r in rows:
        if not 0 <= r["modified"] <= r["awarded"]:
            raise PipelineCheckError(f"{r['key']}: {r['modified']} modified of {r['awarded']}")
