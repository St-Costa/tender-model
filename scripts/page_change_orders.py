"""Appendix of the page: German change orders, from docs/output/change_orders.json.

Kept apart from build_page.py so the page and this section can change on
different branches: build_page only calls change_order_section(co). The
markup uses the page's own components (p.say, .steps/.stp, .side,
figure, .fig-title, .key-in, svg .mval, .badge) and its colour variables.
Every figure comes from the JSON; no number is typed here.
"""

from __future__ import annotations

import html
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


def hbars(items: list[tuple[str, float, str]], title_id: str, title: str) -> str:
    """Horizontal bars: label on the left, value inside the bar (or right of
    it when the bar is short)."""
    w, row, left = 560, 34, 210
    h = row * len(items) + 10
    top = max(v for _, v, _ in items) or 1
    span = w - left - 12
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="{title_id}">',
        f'<title id="{title_id}">{e(title)}</title>',
    ]
    for i, (label, v, text) in enumerate(items):
        y = 5 + i * row
        bw = span * v / top
        inside = bw > 70
        tx = left + bw - 8 if inside else left + bw + 6
        parts.append(
            f'<text class="tick" x="{left - 8}" y="{y + row / 2 + 5:.1f}" '
            f'text-anchor="end">{e(label)}</text>'
            f'<rect x="{left}" y="{y + 4}" width="{bw:.1f}" height="{row - 10}" '
            'style="fill:var(--navy)"/>'
            f'<text class="mval{" inv" if inside else ""}" x="{tx:.1f}" '
            f'y="{y + row / 2 + 5:.1f}" text-anchor="{"end" if inside else "start"}">{text}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def year_bars(cells: list[dict]) -> str:
    """Share of contracts with a published change order, by award year:
    Deutsche Bahn against other buyers, values on the bars."""
    years = sorted({c["year"] for c in cells})
    by = {(c["year"], c["group"]): c for c in cells}
    w, h, pad, left = 560, 300, 40, 20
    top = max(c["modified"] / c["awards"] for c in cells if c["awards"]) * 1.15
    sy = lambda v: h - pad - (h - pad - 14) * v / top  # noqa: E731
    band = (w - left - 10) / len(years)
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="co-t">',
        '<title id="co-t">Share of contracts with a published change order, '
        "Deutsche Bahn and other buyers, by award year</title>",
        f'<line class="grid" x1="{left}" x2="{w - 10}" y1="{sy(0)}" y2="{sy(0)}"/>',
    ]
    series = (("deutsche_bahn", "var(--navy)"), ("other", "var(--f2)"))
    for i, y in enumerate(years):
        x0 = left + i * band
        bw = band * 0.34
        for j, (group, fill) in enumerate(series):
            c = by.get((y, group))
            if not c or not c["awards"]:
                continue
            v = c["modified"] / c["awards"]
            x = x0 + band * 0.14 + j * (bw + band * 0.04)
            tall = sy(0) - sy(v) > 24
            label_y = sy(v) + 18 if tall else sy(v) - 7
            parts.append(
                f'<rect x="{x:.1f}" y="{sy(v):.1f}" width="{bw:.1f}" '
                f'height="{sy(0) - sy(v):.1f}" style="fill:{fill}"/>'
                f'<text class="mval{" inv" if tall else ""}" x="{x + bw / 2:.1f}" '
                f'y="{label_y:.1f}" text-anchor="middle">{pct(v, 1 if v < 0.1 else 0)}</text>'
            )
        parts.append(
            f'<text class="tick" x="{x0 + band / 2:.1f}" y="{h - pad + 22}" '
            f'text-anchor="middle">{y}</text>'
        )
    parts.append("</svg>")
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


def lead_rows(leads: dict) -> str:
    rows = []
    for r in leads["rows"]:
        rows.append(
            f"<tr><td>{e(r['display'])}"
            f'<span class="badge {r["class"]}">{r["class"]}</span></td>'
            f"<td>{num(r['recent_changes'])}</td>"
            f"<td>{round(r['expected'])} of {r['open_contracts']}</td>"
            f"<td>{e(short(r['main_buyer'] or ''))}</td></tr>"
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
    open_ = "–".join(leads["open_years"])
    contractor_bars = hbars(
        [
            (short(c["display"]), c["mods"], num(c["mods"]))
            for c in sorted(co["contractors"], key=lambda c: -c["mods"])[:8]
        ],
        "co-c",
        "Contractors with the most change orders",
    )
    buyer_bars = hbars(
        [(short(b["display"]), b["rate"], pct(b["rate"])) for b in leads["buyers"]],
        "co-b",
        "Buyers whose contracts change most",
    )
    min_mature = min((b["mature_awards"] for b in leads["buyers"]), default=0)
    differs = ms.get("notable", [])
    check = (
        "<b>No</b>: for the same buyer, every contractor gets about as many change orders."
        if not differs
        else f"<b>Yes</b> for {len(differs)} contractors."
    )
    return f"""<h2>Appendix: change orders in Germany</h2>
<p class="say">German buyers publish changes to their construction contracts.<br>
The buyer, not the contractor, decides how many.<br>
So the firms building for high-change buyers will handle change orders: leads for Brickanta.</p>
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
<figure><p class="fig-title">Contractors with the most change orders, {years[0]}–{years[-1]}</p>
{contractor_bars}</figure>
<figure><p class="fig-title">Buyers whose contracts change most</p>
{buyer_bars}
<figcaption>Share of {mature} contracts with a change order; buyers with
{min_mature}+ contracts.</figcaption></figure>
</div>
<h3>Who will handle change orders</h3>
<p class="muted"><b>Hot:</b> change orders in {leads["recent_year"]} and more expected on open
contracts. <b>Warm:</b> one of the two. Open contracts: won in {open_}.</p>
<div class="scroll"><table class="compact"><thead><tr><th>Contractor</th>
<th>Change orders {leads["recent_year"]}</th><th>Open contracts likely to change</th>
<th>Mostly for</th></tr></thead><tbody>{lead_rows(leads)}</tbody></table></div>
<p class="muted">{num(leads["classes"].get("hot", 0))} hot and
{num(leads["classes"].get("warm", 0))} warm contractors in all; the table shows the first.
A buyer renamed after {mature} (DB InfraGO, formerly DB Netz) gets its group's rate.</p>
<figure class="solo"><p class="fig-title">Contracts with a published change order, by award year</p>
<p class="key-in"><span><i style="background:var(--navy)"></i>Deutsche Bahn</span>
<span><i style="background:var(--f2)"></i>other buyers</span></p>
{year_bars(ms["by_award_year"])}
<figcaption>Recent contracts had less time to change.</figcaption></figure>"""
