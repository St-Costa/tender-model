"""Appendix of the page: German change orders, from docs/output/change_orders.json.

Kept apart from build_page.py so the page and this section can change on
different branches: build_page only calls change_order_section(co). The
markup uses the page's own components (p.say, .steps/.stp, .side,
figure, .fig-title, .key-in, svg .mval, .badge) and its colour variables.
Every figure comes from the JSON; no number is typed here.
"""

from __future__ import annotations

import html
import math
import re


def e(x) -> str:
    return html.escape(str(x))


def num(x: float) -> str:
    return f"{x:,.0f}"


def pct(x: float, digits: int = 0) -> str:
    return f"{x * 100:.{digits}f}%"


def short(name: str, n: int = 30) -> str:
    """Buyer and firm names for charts: no booking codes, no business unit."""
    s = re.sub(r"\s*\(.*?\)", "", name or "")
    s = re.split(r"\s+–\s+|,", s)[0].strip()  # en dash or comma; "Friedrich - Schiller" stays
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def steps(*cards: tuple[str, str]) -> str:
    """Numbered step cards, the same markup as the rest of the page."""
    parts = [
        f'<div class="stp"><span class="no">{i}</span><h4>{head}</h4>'
        f'<div class="body">{body}</div></div>'
        for i, (head, body) in enumerate(cards, 1)
    ]
    return f'<div class="steps" style="--n:{len(cards)}">{"".join(parts)}</div>'


def hbars(
    items: list[tuple[str, float, str]],
    title_id: str,
    title: str,
    avg: float,
    avg_text: str,
    sqrt: bool = False,
) -> str:
    """Horizontal bars: label on the left, value inside the bar (or right of
    it when the bar is short), and the average as a solid dark line: the
    colours of the call list's records (bars "won" in --barwin, "expected"
    marker in --fg). With
    sqrt=True the axis is a square root: an average far below the leaders
    sits near zero but clear of it (linear put it on zero, log a third of
    the way across), with gridlines at round values."""
    w, row, left = 560, 34, 210
    axis = 22 if sqrt else 0
    h = row * len(items) + 30 + axis
    top = max(v for _, v, _ in items) or 1
    span = w - left - 12
    if sqrt:

        def sx(v: float) -> float:
            return span * math.sqrt(max(v, 0)) / math.sqrt(top)
    else:

        def sx(v: float) -> float:
            return span * v / top

    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="{title_id}">',
        f'<title id="{title_id}">{e(title)}</title>',
    ]
    if sqrt:
        for t in (100, 500, 1000, 2000, 5000, 10000):
            if t > top:
                break
            x = left + sx(t)
            parts.append(
                f'<line class="grid" x1="{x:.1f}" x2="{x:.1f}" y1="22" y2="{h - axis}"/>'
                f'<text class="tick" x="{x:.1f}" y="{h - 4}" text-anchor="middle">{num(t)}</text>'
            )
    for i, (label, v, text) in enumerate(items):
        y = 25 + i * row
        bw = sx(v)
        inside = bw > 70
        tx = left + bw - 8 if inside else left + bw + 6
        parts.append(
            f'<text class="tick" x="{left - 8}" y="{y + row / 2 + 5:.1f}" '
            f'text-anchor="end">{e(label)}</text>'
            f'<rect x="{left}" y="{y + 4}" width="{bw:.1f}" height="{row - 10}" '
            'style="fill:var(--barwin)"/>'
            f'<text class="mval" x="{tx:.1f}" '
            f'y="{y + row / 2 + 5:.1f}" text-anchor="{"end" if inside else "start"}">{text}</text>'
        )
    ax = left + sx(avg)
    parts.append(
        f'<line x1="{ax:.1f}" x2="{ax:.1f}" y1="18" y2="{h - axis - 2}" '
        'style="stroke:var(--fg);stroke-width:2"/>'
        f'<text class="mval" x="{ax:.1f}" y="13" text-anchor="middle">avg {avg_text}</text>'
        "</svg>"
    )
    return "".join(parts)


def cause_list(causes: dict) -> str:
    """The four shares, summing to 100% after rounding (the rest is "other")."""
    total = sum(causes.values())
    named = [
        ("additional works", causes.get("additional_works", 0)),
        ("unforeseen", causes.get("unforeseen", 0)),
        ("no reason given", causes.get("unknown", 0)),
    ]
    shown = [(label, round(100 * n / total)) for label, n in named]
    shown.append(("other", 100 - sum(p for _, p in shown)))
    return "<ul>" + "".join(f"<li>{label}: {p}%</li>" for label, p in shown) + "</ul>"


CLASS_LABEL = {"hot": "Hot", "warm": "Warm", "cold": "Cold"}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def month(iso: str | None) -> str:
    """ "2025-11-20" -> "Nov '25"."""
    if not iso:
        return ""
    y, m = iso[:7].split("-")
    return f"{MONTHS[int(m) - 1]} '{y[2:]}"


def tone_vs_avg(value: float, avg: float, relative: bool) -> str:
    """Colour against the average lead, as in the call list: "good" above,
    "bad" below, "" within 10% (counts) or 3 points (shares) of it. More
    change orders make a better lead."""
    diff = value / avg - 1 if relative and avg else value - avg
    if abs(diff) < (0.10 if relative else 0.03):
        return ""
    return "good" if diff > 0 else "bad"


def times_avg(value: float, avg: float) -> str:
    """A count against the average, as in the call list: "3×", "0.6×", "~"."""
    if not avg:
        return "~"
    r = value / avg
    if abs(r - 1) < 0.10:
        return "~"
    if r == 0:
        return "0×"
    return f"{r:.0f}×" if r >= 2 else f"{r:.1f}×"


def lead_rows(leads: dict) -> str:
    year = leads["recent_year"]
    avg = leads["averages"]
    rows = []
    for r in leads["rows"]:
        items = []
        for c in r["contracts"]:
            when = month(c.get("signed")) + (f", due {month(c['end'])}" if c.get("end") else "")
            items.append(
                f"<li>({e(when)}) "
                f'<a href="https://ted.europa.eu/en/notice/{e(c["pub"])}">'
                f"{e(short(c['buyer'], 26))}</a>"
                f" · <b>{pct(c['rate'])}</b> contract changes</li>"
            )
        share = r["expected"] / r["open_contracts"] if r["open_contracts"] else 0
        k1 = tone_vs_avg(r["recent_changes"], avg["recent_changes"], relative=True)
        mult = times_avg(r["recent_changes"], avg["recent_changes"])
        k2 = tone_vs_avg(share, avg["likely_share"], relative=False)
        plural = "" if r["open_contracts"] == 1 else "s"
        why = (
            f"<li><b>{num(r['recent_changes'])}</b> change "
            f"order{'' if r['recent_changes'] == 1 else 's'} in {year}"
            + (
                ""
                if not r["recent_changes"]
                else f' (<b class="{k1}">{mult}</b> avg)'
                if mult != "~"
                else " (≈ avg)"
            )
            + "</li>"
            + (
                f"<li><b>{round(r['expected'])}/{r['open_contracts']}</b> "
                f'(<b class="{k2}">{pct(share)}</b>) open contracts likely to change'
                if r["expected"] >= 1
                else f"<li>{r['open_contracts']} open contract{plural}"
                f' · <b class="{k2}">{pct(share)}</b> likely to change'
            )
            + f'<sup class="avg">avg {pct(avg["likely_share"])}</sup></li>'
        )
        rows.append(
            f'<tr class="{r["class"]}"><td class="lead">{e(r["display"])}'
            f'<span class="badge {r["class"]}">{CLASS_LABEL[r["class"]]}</span></td>'
            f'<td data-label="Why they are a lead"><ul>{why}</ul></td>'
            f'<td data-label="Contracts likely to change"><ul>{"".join(items)}</ul></td></tr>'
        )
    return "".join(rows)


def change_order_section(co: dict) -> str:
    """The appendix: who will handle change orders in Germany, and why."""
    if not co:
        return ""
    ms = co["modification_share"]
    summary = ms["summary"]
    leads = ms["leads"]
    years = sorted(co["modifications_by_year"])
    mature = "–".join(leads["mature_years"])
    contractor_bars = hbars(
        [
            (short(c["display"]), c["mods"], num(c["mods"]))
            for c in sorted(co["contractors"], key=lambda c: -c["mods"])[:8]
        ],
        "co-c",
        "Contractors with the most change orders",
        co["contractor_avg_mods"],
        f"{co['contractor_avg_mods']:.0f}",
        sqrt=True,
    )
    buyer_bars = hbars(
        [(short(b["display"]), b["rate"], pct(b["rate"])) for b in leads["buyers"]],
        "co-b",
        "Buyers whose contracts change most",
        leads["overall_rate"],
        pct(leads["overall_rate"]),
    )
    pub = co.get("published_by_country", {})
    de, se = pub.get("DEU", {}), pub.get("SWE", {})
    sweden_note = (
        f"Sweden publishes its construction awards ({num(sum(se['awards'].values()))} in "
        f"{years[0]}–{years[-1]}) but almost none of their changes "
        f"({num(sum(se['modifications'].values()))}); Germany published "
        f"{num(sum(de['modifications'].values()))}. The gap is in publishing, not in the work: "
        "this radar exists only where the data does, and the GTM approach follows the data."
        if de and se
        else ""
    )
    differs = ms.get("notable", [])
    check = (
        "<b>No</b>: for the same buyer, every contractor gets about as many change orders."
        if not differs
        else f"<b>Yes</b> for {len(differs)} contractors."
    )
    return f"""<h2>Change orders for lead classification</h2>
<p class="say">German buyers publish changes to their construction contracts.<br>
Contractors winning contracts from buyers that often change them can be leads for Brickanta.<br>
So can bidders on these buyers' new tenders.</p>
<p class="muted"><b>Note:</b> {sweden_note}</p>
{
        steps(
            (
                "Collect change orders",
                f"{num(co['modifications_total'])} change orders, {years[0]}–{years[-1]}.<br>"
                f"Reason given by the buyer:{cause_list(co['causes_all'])}",
            ),
            (
                "Link each to its contract",
                f"<b>{num(co['modifications_usable'])}</b> linked to the contract they change "
                f"({num(co['contracts_modified'])} contracts).<br>Same buyer checked on both.",
            ),
            (
                "Measure each buyer",
                f"Share of the buyer's {mature} contracts that got a change order.<br>"
                "<b>Why:</b> it says how likely a new contract with that buyer is to change.",
            ),
            (
                "Check the contractor",
                f"Does the contractor matter too? Tested on {num(summary['firms_tested'])} "
                f"contractors.<br>{check}<br><b>So:</b> the buyer alone forecasts change orders.",
            ),
        )
    }
<div class="side">
<figure><p class="fig-title">Contractors with the most change orders, {years[0]}–{years[-1]}
(square-root scale)</p>
{contractor_bars}</figure>
<figure><p class="fig-title">Buyers whose contracts change most</p>
{buyer_bars}
</figure>
</div>
<h3>Lead classification on German change orders</h3>
<dl class="key">
<dt><span class="badge hot">Hot</span></dt><dd>Already handling change orders
({leads["recent_year"]}) · open contracts likely to change</dd>
<dt><span class="badge warm">Warm</span></dt><dd>Only one of the two</dd>
</dl>
<table class="leads"><colgroup><col style="width:22%"><col style="width:26%"><col>
</colgroup><thead><tr><th>Lead</th><th>Why they are a lead</th>
<th>Contracts likely to change (signed, due)</th></tr></thead><tbody>{lead_rows(leads)}</tbody>
</table>"""
