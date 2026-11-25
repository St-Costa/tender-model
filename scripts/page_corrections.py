"""Part 4 of the page: corrections to German tenders, from docs/output/corrections.json.

Kept apart from build_page.py like the change-order section; build_page
only calls corrections_section(tc). Same components and helpers as
page_change_orders. Every figure comes from the JSON.
"""

from __future__ import annotations

from page_change_orders import e, hbars, num, pct, short, steps


def topic_list(s: dict) -> str:
    n = s["with_text"]
    return (
        "<ul>"
        + "".join(
            f"<li>{e(t['topic'])}: {pct(t['corrections'] / n)}</li>"
            for t in sorted(s["topics"], key=lambda t: -t["corrections"])
        )
        + "</ul>"
    )


def corrections_section(tc: dict) -> str:
    if not tc:
        return ""
    buyer_bars = hbars(
        [(short(b["display"]), b["share"], pct(b["share"])) for b in tc["buyers"]],
        "tc-b",
        "Buyers that correct most of their tenders",
        tc["share_corrected"],
        pct(tc["share_corrected"]),
    )
    co = tc["change_order_buyers"]
    above = sum(b["share_corrected"] > tc["share_corrected"] for b in co)
    co_bars = hbars(
        [(short(b["display"]), b["share_corrected"], pct(b["share_corrected"])) for b in co],
        "tc-co",
        "Buyers with most change orders: share of tenders corrected",
        tc["share_corrected"],
        pct(tc["share_corrected"]),
    )
    return f"""<header class="part" id="corrections">
<p class="kicker">Part 4 of 4</p>
<h1>Tender corrections</h1></header>
<h2>1. Buyers that correct their tenders while bidding is open (Germany)</h2>
<p class="say">Before the deadline, a buyer can publish a correction: a missing page, a revised
contract, a later deadline.<br>
When the documents change, every bidder has to find the change and redo part of the work.<br>
Buyers that correct often write the tenders where careful reading pays off.</p>
{
        steps(
            (
                "Collect tenders",
                f"{num(tc['tenders'])} German construction tenders, {e(tc['period'])}, "
                "every published version.",
            ),
            (
                "Find the corrections",
                f"<b>{num(tc['corrections'])}</b> corrections by the buyer on "
                f"<b>{num(tc['tenders_corrected'])}</b> tenders "
                f"({pct(tc['share_corrected'])}).<br>"
                f"{num(tc['docs_changed'])} say the tender documents changed.<br>"
                f"Deutsche Bahn: {pct(tc['share_corrected_db'])} of its tenders; "
                f"other buyers: {pct(tc['share_corrected_other'])}.",
            ),
            (
                "Read what changed",
                f"{num(tc['with_text'])} corrections explain the change. They mention:"
                f"{topic_list(tc)}",
            ),
            (
                "Compare with change orders",
                f"{len(co)} of the {tc['change_order_buyers_charted']} buyers with most "
                f"change orders (Part 3) have enough tenders here.<br>"
                f"<b>{above}</b> of them also correct more tenders than average.",
            ),
        )
    }
<div class="side">
<figure><p class="fig-title">Buyers that correct most of their tenders</p>
<p class="key-in">share of tenders corrected, buyers with {tc["buyers_min_tenders"]}+ tenders</p>
{buyer_bars}</figure>
<figure><p class="fig-title">Buyers with most change orders (Part 3)</p>
<p class="key-in">share of their tenders corrected</p>
{co_bars}</figure>
</div>"""
