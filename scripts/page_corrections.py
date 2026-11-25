"""Part 4 of the page: corrections to German tenders, from docs/output/corrections.json.

Kept apart from build_page.py like the change-order section; build_page
only calls corrections_section(tc). Same components and helpers as
page_change_orders. Every figure comes from the JSON.
"""

from __future__ import annotations

from page_change_orders import CLASS_LABEL, MONTHS, e, hbars, num, pct, short, steps


def day(iso: str) -> str:
    """ "2026-11-18" -> "18 Nov"."""
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]}"


def lead_rows(leads: dict) -> str:
    rows = []
    for r in leads["rows"]:
        items = []
        for t in r["open"]:
            what = ", ".join(t["topics"]) or "documents"
            items.append(
                f"<li>({e(day(t['corrected']))}, due {e(day(t['deadline']))}) "
                f'<a href="https://ted.europa.eu/en/notice/-/detail/{e(t["pub"])}">'
                f"{e(short(t['buyer'], 26))}</a> · {e(what)} changed</li>"
            )
        more = r["open_now"] - len(r["open"])
        if more > 0:
            items.append(f"<li>+{more} more</li>")
        share = r["won_corrected"] / r["won"] if r["won"] else 0.0
        tone = "good" if share > leads["doc_share"] else ""
        why = []
        if r["won_corrected"]:
            plural = "" if r["won_corrected"] == 1 else "s"
            why.append(
                f"<li><b>{r['won_corrected']}</b> won tender{plural} with corrected documents"
                f' · <b class="{tone}">{pct(share)}</b> of {r["won"]} won'
                f'<sup class="avg">avg {pct(leads["doc_share"])}</sup></li>'
            )
        if r["open_now"]:
            plural = "" if r["open_now"] == 1 else "s"
            why.append(
                f"<li><b>{r['open_now']}</b> open tender{plural} of their buyers "
                "just corrected</li>"
            )
        rows.append(
            f'<tr class="{r["class"]}"><td class="lead">{e(r["display"])}'
            f'<span class="badge {r["class"]}">{CLASS_LABEL[r["class"]]}</span></td>'
            f'<td data-label="Why they are a lead"><ul>{"".join(why)}</ul></td>'
            f'<td data-label="Open tenders just corrected"><ul>{"".join(items)}</ul></td></tr>'
        )
    return "".join(rows)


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
    lv = tc["leads"]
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
</div>
<h2>2. Lead classification based on tender corrections (Germany)</h2>
<p class="say">The winners of these tenders: contractors that already redid bids after a
correction, and whose buyers are correcting an open tender right now.<br>
A correction counts here only when the documents changed, not a moved deadline.</p>
<dl class="key">
<dt><span class="badge hot">Hot</span></dt><dd>Won tenders with corrected documents
+ an open tender of their buyers corrected in the last {lv["recent_days"]} days</dd>
<dt><span class="badge warm">Warm</span></dt><dd>Only one of the two</dd>
</dl>
<table class="leads"><colgroup><col style="width:22%"><col style="width:30%"><col>
</colgroup><thead><tr><th>Lead</th><th>Why they are a lead</th>
<th>Open tenders just corrected (corrected, due)</th></tr></thead>
<tbody>{lead_rows(lv)}</tbody></table>"""
