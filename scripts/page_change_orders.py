"""Appendix of the page: German change orders, from docs/output/change_orders.json.

Kept apart from build_page.py so the page and this section can change on
different branches: build_page only calls change_order_section(co). The
markup uses the page's own components (p.say, .steps/.stp, figure.solo,
.fig-title, .key-in, svg .mval, details.brief) and its colour variables.
Every figure comes from the JSON; no number is typed here.
"""

from __future__ import annotations

import html


def e(x) -> str:
    return html.escape(str(x))


def num(x: float) -> str:
    return f"{x:,.0f}"


def pct(x: float, digits: int = 0) -> str:
    return f"{x * 100:.{digits}f}%"


def steps(*cards: tuple[str, str]) -> str:
    """Numbered step cards, the same markup as the rest of the page."""
    parts = [
        f'<div class="stp"><span class="no">{i}</span><h4>{head}</h4>'
        f'<div class="body">{body}</div></div>'
        for i, (head, body) in enumerate(cards, 1)
    ]
    return f'<div class="steps" style="--n:{len(cards)}">{"".join(parts)}</div>'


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
    for i, y in enumerate(years):
        x0 = left + i * band
        bw = band * 0.34
        for j, (group, fill) in enumerate(
            (("deutsche_bahn", "var(--navy)"), ("other", "var(--f2)"))
        ):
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


def table(head: list[str], rows: list[list]) -> str:
    th = "".join(f"<th>{h}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return (
        f'<div class="scroll"><table class="compact"><thead><tr>{th}</tr></thead>'
        f"<tbody>{body}</tbody></table></div>"
    )


def change_order_section(co: dict) -> str:
    """The appendix, short: what is published, the buyer effect, the test."""
    if not co:
        return ""
    ms = co["modification_share"]
    allr = ms["all_awards"]
    summary = ms["summary"]
    notable = ms.get("notable", [])
    years = sorted(co["modifications_by_year"])
    span = f"{years[0]}–{years[-1]}"
    causes = co["causes_all"]
    total = sum(causes.values())
    sens = ms.get("sensitivity", [])
    robust = all(not v["flagged"] for v in sens)
    if notable:
        result = (
            f"<b>{len(notable)} contractors</b> differ from their buyers: "
            + ", ".join(e(r["display"]) for r in notable)
            + "."
        )
    else:
        result = "<b>No contractor</b> differs from its buyers."
    if sens:
        result += (
            f"<br>Same result in {len(sens)} other set-ups."
            if robust
            else "<br>Not the same in every other set-up."
        )
    top = co["top_decile"]
    contractor_rows = [
        [e(c["display"]), c["contracts"], num(c["mods"])] for c in co["contractors"][:8]
    ]
    buyer_rows = [
        [e(b.get("display", b["buyer"])), b["contracts"], num(b["mods"])] for b in co["buyers"][:8]
    ]
    return f"""<h2>Appendix: change orders in Germany</h2>
<p class="say">German buyers publish changes to public construction contracts on TED.<br>
The buyer, not the contractor, decides how often changes show up.<br>
Deutsche Bahn: {pct(allr["deutsche_bahn"]["share"])} of its contracts. Other buyers:
{pct(allr["other"]["share"], 1)}.</p>
{
        steps(
            (
                "Collect change orders",
                f"{num(co['modifications_total'])} change orders, {span}.<br>"
                f"Reason given by the buyer:<ul>"
                f"<li>additional works: {pct(causes.get('additional_works', 0) / total)}</li>"
                f"<li>unforeseen: {pct(causes.get('unforeseen', 0) / total)}</li></ul>",
            ),
            (
                "Link to the contract",
                f"Each change order points to the contract it changes.<br>"
                f"<b>{num(co['modifications_usable'])}</b> linked to "
                f"{num(co['contracts_modified'])} contracts, buyer checked on both.",
            ),
            (
                "Compare with the buyer",
                "Expected share: how often the buyer's other contracts change.<br>"
                f"{num(summary['firms_tested'])} contractors with "
                f"{summary['min_awards']}+ contracts.<br>"
                "Binomial test, corrected for testing many.",
            ),
            ("Result", result),
        )
    }
<figure class="solo"><p class="fig-title">Contracts with a published change order, by award year</p>
<p class="key-in"><span><i style="background:var(--navy)"></i>Deutsche Bahn</span>
<span><i style="background:var(--f2)"></i>other buyers</span></p>
{year_bars(ms["by_award_year"])}
<figcaption>Recent contracts had less time to change.</figcaption></figure>
<div class="side"><div><p class="fig-title">Where change orders pile up</p>
<ul class="movers">
<li><b>{pct(top["mod_share"])}</b> of change orders sit on one tenth of the changed contracts</li>
<li><b>{pct(top["db_share"])}</b> of those contracts are Deutsche Bahn's</li>
<li>Median change: <b>+{pct(co["growth"]["median_growth"], 1)}</b> of contract value</li>
</ul></div></div>
<p><b>For sales:</b> Deutsche Bahn's contractors are where change-order work is public and
can be sized.</p>
<details class="brief"><summary>Tables: contractors and buyers with the most change orders</summary>
{table(["Contractor", "Contracts changed", "Change orders"], contractor_rows)}
{table(["Buyer", "Contracts changed", "Change orders"], buyer_rows)}
</details>"""
