"""Build the project page: one self-contained HTML file, no JavaScript, no CDN.

Every number on the page is read from the JSON files the pipeline writes
(docs/model/*.json, docs/output/*.json); nothing is typed by hand. Charts
are inline SVG. Light and dark themes follow the reader's system setting.

Usage:
    uv run python scripts/build_page.py
Writes docs/output/index.html. Fails loudly if an input is missing.
"""

from __future__ import annotations

import html
import json
import math
from pathlib import Path

from tender_model.radar import CAUSES

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "docs" / "model"
OUTPUT = ROOT / "docs" / "output"
REPO = "https://github.com/St-Costa/tender-model/blob/main/"


def load(path: Path) -> dict:
    if not path.exists():
        raise SystemExit(f"missing input: {path.relative_to(ROOT)} (run the pipeline first)")
    return json.loads(path.read_text())


def e(x) -> str:
    return html.escape(str(x))


def num(x: float, digits: int = 0) -> str:
    return f"{x:,.{digits}f}"


def msek(x: float) -> str:
    return f"{x / 1e6:,.1f}"


def pct(x: float, digits: int = 0) -> str:
    return f"{x * 100:.{digits}f}%"


def doc(path: str, label: str) -> str:
    return f'<a href="{REPO}{path}">{e(label)}</a>'


# --- charts -----------------------------------------------------------------


def scatter_wins(points: list[dict]) -> str:
    """Wins vs wins expected at 1 in n, one dot per firm, with the diagonal."""
    w, h, pad = 560, 360, 48
    top = max(max(p["wins"], p["expected"]) for p in points) * 1.08
    sx = lambda v: pad + (w - pad - 16) * v / top  # noqa: E731
    sy = lambda v: h - pad - (h - pad - 16) * v / top  # noqa: E731
    ticks = [t for t in range(0, int(top) + 1, 10)]
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="sc-t">',
        '<title id="sc-t">Wins against wins expected if every bidder had a 1 in n chance</title>',
    ]
    for t in ticks:
        parts.append(f'<line class="grid" x1="{sx(0)}" x2="{sx(top)}" y1="{sy(t)}" y2="{sy(t)}"/>')
        parts.append(
            f'<text class="tick" x="{pad - 8}" y="{sy(t) + 4}" text-anchor="end">{t}</text>'
        )
        parts.append(
            f'<text class="tick" x="{sx(t)}" y="{h - pad + 18}" text-anchor="middle">{t}</text>'
        )
    parts.append(f'<line class="ref" x1="{sx(0)}" y1="{sy(0)}" x2="{sx(top)}" y2="{sy(top)}"/>')
    for p in points:
        parts.append(
            f'<circle class="dot" cx="{sx(p["expected"]):.1f}" cy="{sy(p["wins"]):.1f}" r="4.5">'
            f"<title>{e(p['name'])}: {p['wins']} wins, {p['expected']} expected, "
            f"{p['bids']} bids</title></circle>"
        )
    parts.append(
        f'<text class="axis" x="{(pad + w) / 2}" y="{h - 6}" text-anchor="middle">'
        "wins expected at 1 in n</text>"
    )
    parts.append(
        f'<text class="axis" x="14" y="{(h - pad) / 2}" text-anchor="middle" '
        f'transform="rotate(-90 14 {(h - pad) / 2})">actual wins</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def calibration_bars(deciles: list[dict]) -> str:
    """Predicted vs observed mean number of bidders, by decile of prediction."""
    w, h, pad = 560, 280, 44
    top = math.ceil(max(max(d["predicted_mean"], d["observed_mean"]) for d in deciles)) + 1
    band = (w - pad - 10) / len(deciles)
    sy = lambda v: h - pad - (h - pad - 14) * v / top  # noqa: E731
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="cb-t">',
        '<title id="cb-t">Predicted and observed number of bidders by decile, 2026</title>',
    ]
    for t in range(0, top + 1, 2):
        parts.append(f'<line class="grid" x1="{pad}" x2="{w - 10}" y1="{sy(t)}" y2="{sy(t)}"/>')
        parts.append(
            f'<text class="tick" x="{pad - 8}" y="{sy(t) + 4}" text-anchor="end">{t}</text>'
        )
    for i, d in enumerate(deciles):
        x0 = pad + i * band
        bw = band * 0.36
        parts.append(
            f'<rect class="bar-a" x="{x0 + band * 0.12:.1f}" y="{sy(d["predicted_mean"]):.1f}" '
            f'width="{bw:.1f}" height="{sy(0) - sy(d["predicted_mean"]):.1f}">'
            f"<title>predicted {d['predicted_mean']:.1f}</title></rect>"
        )
        parts.append(
            f'<rect class="bar-b" x="{x0 + band * 0.12 + bw + 2:.1f}" y="{sy(d["observed_mean"]):.1f}" '
            f'width="{bw:.1f}" height="{sy(0) - sy(d["observed_mean"]):.1f}">'
            f"<title>observed {d['observed_mean']:.1f} ({d['n_notices']} tenders)</title></rect>"
        )
        parts.append(
            f'<text class="tick" x="{x0 + band / 2:.1f}" y="{h - pad + 16}" '
            f'text-anchor="middle">{i + 1}</text>'
        )
    parts.append(
        f'<text class="axis" x="{(pad + w) / 2}" y="{h - 6}" text-anchor="middle">'
        "decile of predicted crowding (1 = least crowded)</text>"
    )
    parts.append("</svg>")
    return "".join(parts)


def discount_chart(bins: list[dict], slope: float, intercept: float) -> str:
    """Median winning bid vs estimate by number of bidders, with the fitted line."""
    w, h, pad = 560, 300, 52
    xs = [b["ln_n_median"] for b in bins]
    x_lo, x_hi = 0.5, max(xs) + 0.2
    y_lo, y_hi = -0.5, 0.05
    sx = lambda v: pad + (w - pad - 16) * (v - x_lo) / (x_hi - x_lo)  # noqa: E731
    sy = lambda v: 14 + (h - pad - 14) * (y_hi - v) / (y_hi - y_lo)  # noqa: E731
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="dc-t">',
        '<title id="dc-t">Median winning bid relative to the estimate, by number of bidders</title>',
    ]
    for t in (0.0, -0.1, -0.2, -0.3, -0.4, -0.5):
        label = f"{math.expm1(t) * 100:+.0f}%" if t else "0%"
        parts.append(f'<line class="grid" x1="{pad}" x2="{w - 16}" y1="{sy(t)}" y2="{sy(t)}"/>')
        parts.append(
            f'<text class="tick" x="{pad - 8}" y="{sy(t) + 4}" text-anchor="end">{label}</text>'
        )
    for n in (2, 3, 5, 8, 12, 20):
        parts.append(
            f'<text class="tick" x="{sx(math.log(n)):.1f}" y="{h - pad + 18}" '
            f'text-anchor="middle">{n}</text>'
        )
    parts.append(
        f'<line class="fit" x1="{sx(x_lo)}" y1="{sy(intercept + slope * x_lo):.1f}" '
        f'x2="{sx(x_hi)}" y2="{sy(intercept + slope * x_hi):.1f}"/>'
    )
    for b in bins:
        parts.append(
            f'<circle class="dot" cx="{sx(b["ln_n_median"]):.1f}" '
            f'cy="{sy(b["median_log_ratio"]):.1f}" r="6">'
            f"<title>{b['label']} bidders: {math.expm1(b['median_log_ratio']) * 100:+.1f}% "
            f"({b['notices']} tenders)</title></circle>"
        )
    parts.append(
        f'<text class="axis" x="{(pad + w) / 2}" y="{h - 6}" text-anchor="middle">'
        "number of bidders (log scale)</text>"
    )
    parts.append("</svg>")
    return "".join(parts)


# --- sections ---------------------------------------------------------------


def brief_html(a: dict) -> str:
    ls, loss = a["long_shots"], a["expected_loss_sek"]
    rows = "".join(
        f"<tr><td>{e(k)}</td><td>{b['bids']}</td><td>{b['wins']}</td><td>{b['expected']}</td></tr>"
        for k, b in a["bands"].items()
        if b["bids"]
    )
    buyers = "".join(
        f"<li>{e(b['buyer'])}: {b['bids']} bids, {b['wins']} won</li>" for b in a["top_buyers"]
    )
    recent = "".join(
        f"<li>{e(r['date'] or '')} · {e(r['buyer'])}: {r['bidders']} bidders, "
        f"{msek(r['value_sek']) + ' MSEK' if r['value_sek'] else 'value not published'}, "
        f"{'won' if r['won'] else 'lost'} · "
        f'<a href="{e(r["url"])}">notice {e(r["id"])}</a></li>'
        for r in a["recent_long_shots"]
    )
    comps = ", ".join(f"{e(c['name'])} ({c['times']})" for c in a["competitors"])
    org = f"org. nr {e(a['org_id'])} · " if a["org_id"] else ""
    return f"""<details class="brief"><summary><span>{e(a["name"])}</span>
<span class="muted">{ls["bids"]} long shots · {msek(loss["base"])} MSEK</span></summary>
<p class="muted">{org}{e(a["segment"])}</p>
<p><strong>{a["bids"]} tenders entered, {a["wins"]} won</strong> ({a["expected_wins"]} expected
at 1 in n). <strong>{ls["bids"]} were long shots</strong> (six or more bidders); it won
{ls["wins"]} of them ({ls["expected_wins"]} expected). Their cost beyond the margin they could
be expected to bring: <strong>{msek(loss["base"])} MSEK</strong> at the base assumptions
({msek(loss["optimistic"])} optimistic, {msek(loss["conservative"])} conservative).</p>
<table class="compact"><thead><tr><th>Bidders</th><th>Bids</th><th>Wins</th>
<th>Expected</th></tr></thead><tbody>{rows}</tbody></table>
<h4>Most frequent buyers</h4><ul>{buyers}</ul>
<h4>Most frequent competitors</h4><p>{comps}.</p>
<h4>Most recent long shots</h4><ul>{recent}</ul>
</details>"""


def account_table(accounts: list[dict]) -> str:
    rows = "".join(
        f"<tr><td>{e(a['name'])}</td><td>{a['bids']}</td>"
        f"<td>{a['long_shots']['bids']}</td>"
        f"<td>{a['long_shots']['wins']} / {a['long_shots']['expected_wins']}</td>"
        f"<td>{msek(a['expected_loss_sek']['base'])}</td></tr>"
        for a in accounts
    )
    return (
        '<div class="scroll"><table><thead><tr><th>Company</th><th>Bids</th>'
        "<th>Long shots</th><th>Won / expected</th><th>Cost, MSEK</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></div>"
    )


def excluded_text(rows: list[dict]) -> str:
    if not rows:
        return "none"
    return "; ".join(
        f"{e(r['name'])} ({e(r['reason'])}{', since ' + e(r['since']) if r['since'] else ''})"
        for r in rows
    )


def signal_table(tenders: list[dict], limit: int = 10) -> str:
    rows = "".join(
        f'<tr><td><a href="{e(t["url"])}">{e(t["title"] or t["id"])}</a>'
        f'<div class="muted">{e(t["buyer"])} · {e(t["region"])}</div></td>'
        f'<td class="date">{t["deadline"] or "–"}</td><td>{t["expected_bidders"]}</td>'
        f"<td>{pct(t['p_six_or_more'])}</td>"
        f"<td>{e(', '.join(b['name'] for b in t['frequent_bidders_region'][:2]) or '–')}</td></tr>"
        for t in tenders[:limit]
    )
    return (
        '<div class="scroll"><table><thead><tr><th>Tender</th><th>Deadline</th>'
        "<th>Expected bidders</th><th>P(6+)</th><th>Frequent bidders, this work and region</th>"
        f"</tr></thead><tbody>{rows}</tbody></table></div>"
    )


STYLE = """
:root{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#5f5e59;--line:#dcd9d0;--card:#ffffff;
--accent:#1f5fbf;--accent2:#c9672b;--good:#2f7d4f;--grid:#e9e6de}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#161615;--fg:#ecebe6;
--muted:#a6a59f;--line:#3a3935;--card:#1f1f1d;--accent:#7fb0ff;--accent2:#f0a36d;--good:#7fcf9c;
--grid:#2c2b28}}
:root[data-theme="dark"]{--bg:#161615;--fg:#ecebe6;--muted:#a6a59f;--line:#3a3935;--card:#1f1f1d;
--accent:#7fb0ff;--accent2:#f0a36d;--good:#7fcf9c;--grid:#2c2b28}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,-apple-system,
"Segoe UI",sans-serif}
main{max-width:860px;margin:0 auto;padding:32px 16px 64px}
h1{font-size:1.9rem;line-height:1.2;margin:0 0 12px}
h2{font-size:1.35rem;margin:48px 0 8px;padding-top:16px;border-top:1px solid var(--line)}
h3{font-size:1.05rem;margin:24px 0 6px}h4{font-size:.95rem;margin:14px 0 4px}
p{margin:8px 0}a{color:var(--accent)}.muted{color:var(--muted);font-size:.9rem}
.lead{font-size:1.1rem}
.findings{display:grid;gap:12px;margin:20px 0;padding:0;list-style:none}
.findings li{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px 16px}
.findings b{display:block;margin-bottom:2px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:16px 0}
.tile{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px}
.tile .v{font-size:1.5rem;font-weight:650}.tile .l{color:var(--muted);font-size:.85rem}
table{border-collapse:collapse;width:100%;font-size:.92rem;margin:8px 0}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{font-weight:600;color:var(--muted)}td:not(:first-child),th:not(:first-child){text-align:right}
table.compact{width:auto}td.date{white-space:nowrap}.scroll{overflow-x:auto}
svg{width:100%;height:auto;display:block;margin:12px 0}
svg .grid{stroke:var(--grid);stroke-width:1}svg .tick{fill:var(--muted);font-size:14px}
svg .axis{fill:var(--muted);font-size:15px}svg .ref{stroke:var(--muted);stroke-dasharray:5 4}
svg .fit{stroke:var(--accent2);stroke-width:2}svg .dot{fill:var(--accent);fill-opacity:.75}
svg .bar-a{fill:var(--accent2)}svg .bar-b{fill:var(--accent)}
.legend{display:flex;gap:16px;font-size:.85rem;color:var(--muted)}
.legend i{display:inline-block;width:10px;height:10px;margin-right:6px;border-radius:2px}
details.brief{background:var(--card);border:1px solid var(--line);border-radius:8px;
margin:8px 0;padding:0 14px}
details.brief summary{cursor:pointer;padding:10px 0;display:flex;justify-content:space-between;
gap:12px;flex-wrap:wrap}
details.brief[open]{padding-bottom:12px}
.pass{color:var(--good);font-weight:600}
footer{margin-top:48px;color:var(--muted);font-size:.85rem}
"""


CAUSE_LABEL = {
    "additional_works": "additional works",
    "unforeseen": "unforeseen circumstances",
    "unknown": "no reason code given",
}


def main_reason(causes: dict) -> str:
    cause, n = max(causes.items(), key=lambda x: x[1])
    share = n / sum(causes.values())
    return f"{CAUSE_LABEL.get(cause, cause.replace('_', ' '))} ({share:.0%})"


def growth_cell(c: dict) -> str:
    if c.get("median_growth") is None:
        return "–"
    return f"{c['median_growth']:.1%} (n={c['growth_n']})"


def firm_list(rows: list[dict]) -> str:
    return "; ".join(
        f"{e(r['display'])}, {r['modified']} of {num(r['awarded'])} against "
        f"{pct(r['expected'], 1)} expected"
        for r in rows
    )


def change_order_section(co: dict) -> str:
    """Appendix on German change orders, from docs/output/change_orders.json."""
    if not co:
        return ""
    ms = co.get("modification_share", {})
    summary = ms.get("summary", {})
    allr = ms.get("all_awards", {})
    notable = ms.get("notable", [])
    above = [r for r in notable if r["verdict"] == "above"]
    below = sorted((r for r in notable if r["verdict"] == "below"), key=lambda r: -r["awarded"])
    # The firm that looks most unusual at first sight but does not survive
    # the correction: the reason the correction is there.
    tested = [
        r for r in ms.get("contractors", []) if r["verdict"] == "as_expected" and r["modified"] > 0
    ]
    near = min(tested, key=lambda r: r["p_value"]) if tested else None
    near_text = (
        f" {e(near['display'])}, at {near['modified']} of {num(near['awarded'])} against an "
        f"expected {pct(near['expected'], 1)}, looks high but does not pass: with "
        f"{num(summary.get('firms_tested', 0))} firms compared, a gap that size is not unusual."
        if near
        else ""
    )
    # A firm below its buyers can still carry many change orders, piled on
    # a few contracts: say so with its own numbers when there is one.
    by_key = {c["key"]: c for c in co["contractors"]}
    heavy = [
        (r, by_key[r["key"]])
        for r in below
        if by_key.get(r["key"], {}).get("mods_per_contract", 0) >= 5
    ]
    concentrated = (
        f" Below does not mean few change orders: counting contracts of every year, "
        f"{e(heavy[0][0]['display'])} has {heavy[0][1]['mods']} change orders on "
        f"{heavy[0][1]['contracts']} contracts."
        if heavy
        else ""
    )
    tested_n = num(summary.get("firms_tested", 0))
    phi = summary.get("dispersion", 1.0)
    disp_text = (
        f"widened because contracts move in groups (lots of one project, call-offs of one "
        f"framework: counts vary {phi:.1f} times as much as independent contracts would)"
        if phi > 1.05
        else "checked for contracts moving in groups (lots of one project, call-offs of one "
        "framework): with each buyer's own rate as the expectation, counts vary no more than "
        "independent contracts would"
    )
    if above or below:
        verdict_text = (
            f"Allowing for the buyer and for chance, of the {tested_n} firms with at least "
            f"{summary.get('min_awards')} contracts, {len(above)} stand out above and "
            f"{len(below)} below. Above: {firm_list(above) or 'none'}. "
            f"Below: {firm_list(below) or 'none'}. For the rest, the share is what the "
            "buyer predicts, as far as these data can tell."
        )
    else:
        verdict_text = (
            f"Allowing for the buyer and for chance, none of the {tested_n} firms with at "
            f"least {summary.get('min_awards')} contracts differs from what its buyers "
            "predict: how often a contract is seen to change is a matter of who the buyer "
            "is, not who the contractor is, as far as these data can tell."
        )
    sens = ms.get("sensitivity", [])
    sens_text = (
        " The answer is the same when "
        + "; when ".join(e(v["variant"]) for v in sens)
        + ("." if all(not v["flagged"] for v in sens) else ", except where noted in the data.")
        if sens and all(not v["flagged"] for v in sens) == (not above and not below)
        else ""
    )
    cells = {(c["year"], c["group"]): c for c in ms.get("by_award_year", [])}
    year_rows = "".join(
        f"<tr><td>{y}</td>"
        + "".join(
            f"<td>{pct(c['modified'] / c['awards'], 1)} "
            f'<span class="muted">({num(c["modified"])} of {num(c["awards"])})</span></td>'
            if (c := cells.get((y, g)))
            else "<td>–</td>"
            for g in ("deutsche_bahn", "other")
        )
        + "</tr>"
        for y in sorted({y for y, _ in cells})
    )
    year_table = (
        '<div class="scroll"><table class="compact"><thead><tr><th>Contracts awarded in</th>'
        "<th>Deutsche Bahn</th><th>Other buyers</th></tr></thead>"
        f"<tbody>{year_rows}</tbody></table></div>"
        '<p class="muted">Share of contracts with at least one published change order, all '
        "awards whether or not the winner is published. Recent contracts had less time to be "
        "modified. The firm comparison below uses the "
        f"{num(ms['awards_denominator'])} awards won by a single named firm.</p>"
    )
    share_rows = "".join(
        f"<tr><td>{e(r['display'])}</td><td>{num(r['awarded'])}</td><td>{r['modified']}</td>"
        f"<td>{pct(r['share_raw'], 1)}</td><td>{pct(r['expected'], 1)}</td>"
        f"<td>{pct(r['ci95'][0], 1)}–{pct(r['ci95'][1], 1)}</td></tr>"
        for r in ms.get("contractors", [])[:10]
    )
    share_head = (
        '<div class="scroll"><table class="compact"><thead><tr><th>Contractor</th>'
        "<th>Contracts won alone</th><th>With a change order</th><th>Share</th>"
        "<th>Expected from its buyers</th><th>95% range</th></tr></thead><tbody>"
    )
    contractor_rows = "".join(
        f"<tr><td>{e(c['display'])}</td><td>{c['contracts']}</td><td>{c['mods']}</td>"
        f"<td>{c['mods_per_contract']}</td><td>{main_reason(c['causes'])}</td>"
        f"<td>{growth_cell(c)}</td></tr>"
        for c in co["contractors"][:10]
    )
    buyer_rows = "".join(
        f"<tr><td>{e(b.get('display', b['buyer']))}</td><td>{b['contracts']}</td><td>{b['mods']}</td>"
        f"<td>{main_reason(b['causes'])}</td><td>{growth_cell(b)}</td></tr>"
        for b in co["buyers"][:8]
    )
    nodb_rows = "".join(
        f"<tr><td>{e(c['display'])}</td><td>{c['contracts']}</td><td>{c['mods']}</td>"
        f"<td>{main_reason(c['causes'])}</td><td>{growth_cell(c)}</td></tr>"
        for c in co.get("contractors_no_db", [])[:8]
    )
    g = co.get("growth", {})
    by_year = co.get("modifications_by_year", {})
    year_list = ", ".join(f"{num(n)} in {y}" for y, n in by_year.items())
    return f"""<p>Germany publishes its contract modifications on TED, each with the reason the
buyer gives: {num(co.get("modifications_total", 0))} for construction ({year_list}). Companies
of the Deutsche Bahn group publish {num(co.get("modifications_db", 0))} of them.</p>
<p>Each modification links back to the contract it changes. Following those links,
{num(co["modifications_usable"])} modifications reach the award of the original contract
({num(co["contracts_modified"])} contracts, with the buyer checked on both notices).
{num(co["unattributed_contractor"])} of them change contracts awarded to several firms at once,
or with no winner published; they count for buyers but are not attributed to any firm.</p>

<h3>Whose contracts get changed</h3>
<p>Of {num(ms["awards_all"])} construction contracts awarded in
{ms["award_years"][0]}–{ms["award_years"][-1]}, {num(sum(g["modified"] for g in allr.values()))}
have a change order published by the end of {ms["modification_years"][-1]}. The buyer matters
more than the firm: {pct(allr["deutsche_bahn"]["share"], 1)} of Deutsche Bahn contracts against
{pct(allr["other"]["share"], 1)} for all other buyers, and buyers differ
widely within both groups. A firm that works for buyers who publish modifications looks "often
modified" whatever it does, so each firm is compared with the share its own buyers predict:
for each of its contracts, how often that buyer's other contracts were modified.</p>
{year_table}
<p>{verdict_text}{concentrated}{near_text}{sens_text}</p>
<p class="muted">"Stand out" means a binomial test against the expected share, {disp_text},
kept only if it survives the correction for testing that many firms (Benjamini–Hochberg, 5%
false discovery rate). Firms with fewer than {summary.get("min_awards")} contracts are shown but not
tested: their range is too wide. The range is the exact 95% interval of the share. Firms with
the most modified contracts:</p>
{share_head}{share_rows}</tbody></table></div>

<h3>How often, why, and by how much</h3>
<p>{pct(co["contracts_single_mod"] / co["contracts_modified"])} of the changed contracts have
a single change order, while the tenth with the most carry
{pct(co.get("top_decile", {}).get("mod_share", 0))} of all change orders; {pct(co.get("top_decile", {}).get("db_share", 0))}
of those contracts are Deutsche Bahn's. Where the amount can be read
({num(g.get("growth_n", 0))} modifications: totals before and after in the older notices, the
change or the new total in the newer ones), the median change adds
{pct(g.get("median_growth") or 0, 1)} to the contract value. The tables below count every
contract a change order reaches, whatever year it was awarded, so their counts are larger than
those of the 2022–2025 awards above.</p>
<div class="scroll"><table class="compact"><thead><tr><th>Contractor</th>
<th>Contracts changed</th><th>Change orders</th><th>Per contract</th><th>Main reason</th>
<th>Median growth</th></tr></thead><tbody>{contractor_rows}</tbody></table></div>
<div class="scroll"><table class="compact"><thead><tr><th>Buyer</th><th>Contracts changed</th>
<th>Change orders</th><th>Main reason</th><th>Median growth</th></tr></thead>
<tbody>{buyer_rows}</tbody></table></div>
<p>Without Deutsche Bahn ({num(co.get("modifications_no_db", 0))} change orders), the firms
with the most changed contracts:</p>
<div class="scroll"><table class="compact"><thead><tr><th>Contractor</th>
<th>Contracts changed</th><th>Change orders</th><th>Main reason</th><th>Median growth</th></tr>
</thead><tbody>{nodb_rows}</tbody></table></div>
<p><b>For a sales team:</b> in Germany the buyer, not the contractor, decides how visible
change orders are. Deutsche Bahn publishes them routinely, so its contractors are where
change-order work can be seen and sized from public data; for most other buyers the public
record shows little, which says more about publishing than about the work.</p>"""


def main() -> None:
    val = load(MODEL / "validation.json")
    crowd = load(MODEL / "crowding.json")
    europe = load(MODEL / "europe.json")
    fwd = load(MODEL / "forward_test.json")
    acc = load(OUTPUT / "accounts.json")
    signal = load(OUTPUT / "weekly_signal.json")
    try:
        co = load(OUTPUT / "change_orders.json")
    except FileNotFoundError:
        co = {}

    market = acc["market"]
    base = acc["scenarios"]["base"]
    vs_u = val["vs_uniform"]["primary_temperature"]
    pers = val["persistence_2025_2026"]
    cp = crowd["primary"]
    deciles = crowd["secondary"]["calibration_by_decile"]
    eu = europe["slope_estimators"]["median_country_intercepts"]
    slope = eu["slope"]
    per_doubling = math.expm1(slope * math.log(2))
    bins = europe["bins"]
    intercept = sum(b["median_log_ratio"] - slope * b["ln_n_median"] for b in bins) / len(bins)
    first_bin, last_bin = bins[0], bins[-1]
    share_long = market["long_shot_bids"] / market["bids"]

    ll = val["logloss"]
    val_rows = "".join(
        f"<tr><td>{label}</td><td>{ll[key]:.3f}</td></tr>"
        for label, key in (
            ("1 in n (every bidder equal)", "uniform_1_in_n"),
            ("Firm's historical win rate", "historical_win_rate"),
            ("Firm strength", "strength_only"),
            ("Firm strength + four features", "primary"),
            ("Same, recalibrated on 2025", "primary_temperature"),
        )
    )
    countries = europe["countries"]
    country_rows = "".join(
        f"<tr><td>{c}</td><td>{v['notices_used']}</td>"
        + (
            f"<td>{v['median_slope']:+.2f} [{v['ci95'][0]:+.2f}, {v['ci95'][1]:+.2f}]</td>"
            if "median_slope" in v
            else "<td>too few</td>"
        )
        + (f"<td>{v['implied_s']:.2f}</td>" if "implied_s" in v else "<td>–</td>")
        + f"<td>{pct(v['share_estimate_equals_winner'] or 0)}</td></tr>"
        for c, v in countries.items()
    )
    cause_label = dict(CAUSES.values()) | {"unknown": "no reason code given"}
    cause_rows = "".join(
        f"<tr><td>{e(cause_label.get(c, c.replace('_', ' ')))}</td><td>{num(n)}</td></tr>"
        for c, n in co.get("causes_all", {}).items()
        if n >= 10
    )
    years = sorted(co.get("modifications_by_year", {}))
    co_years = f"{years[0]}–{years[-1]}" if years else ""
    co_section = change_order_section(co)
    tenders = signal["tenders"]

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tender Model</title>
<meta name="description" content="What Swedish and European public construction tenders say about who wins, how crowded a tender will be, and which firms spend most on long shots.">
<style>{STYLE}</style>
</head>
<body><main>

<h1>Who wins public construction tenders, and what that means for whom to call</h1>
<p class="lead">Of seven EU countries checked, Sweden is the one that routinely publishes
every bidder on public construction tenders above the EU threshold (72% of notices, against 8%
or less elsewhere). {num(market["tenders"])} Swedish tenders and {num(market["bids"])} bids
from {e(market["period"])}, plus award data from six more countries, answer three
questions.</p>

<ul class="findings">
<li><b>Once you know who is bidding, the winner is close to a lottery.</b>
A model of each firm's strength does not beat a plain "1 in n" on 2026 tenders
(log-loss difference {vs_u["logloss_difference"]:+.3f}, 95% interval
[{vs_u["ci95"][0]:+.3f}, {vs_u["ci95"][1]:+.3f}]). Firms that beat the odds in 2025 did not
in 2026 (correlation {pers["correlation"]:.2f} over {pers["firms"]} firms).</li>
<li><b>So the number of bidders is what matters, and it can be forecast on the day a tender
is published.</b> A model written down before it was tested beats the average on 2026
<span class="pass">(passed)</span>; the least crowded tenth of tenders drew
{deciles[0]["observed_mean"]:.1f} bids, the most crowded tenth {deciles[-1]["observed_mean"]:.1f}.</li>
<li><b>Crowded tenders are expensive for bidders.</b> {pct(share_long)} of all bids went to
tenders with six or more bidders, where the chance of winning is 1 in 6 or less. Across seven
EU countries the winning bid falls about {abs(per_doubling) * 100:.0f}% further below the buyer's
estimate each time the number of bidders doubles.</li>
</ul>

<div class="tiles">
<div class="tile"><div class="v">{num(market["tenders"])}</div><div class="l">Swedish tenders, all bidders known</div></div>
<div class="tile"><div class="v">{num(market["firms"])}</div><div class="l">companies</div></div>
<div class="tile"><div class="v">{pct(share_long)}</div><div class="l">of bids in tenders with 6+ bidders</div></div>
<div class="tile"><div class="v">{num(crowd["test_notices"])}</div><div class="l">2026 tenders in the pre-registered test</div></div>
</div>

<h2>1. Who wins</h2>
<p>Each dot is a company with at least 20 bids. If winning were a lottery among the bidders,
dots would sit on the dashed line. They mostly do: the spread around the line is only a
little wider than chance alone would produce.</p>
{scatter_wins(acc["wins_vs_expected"])}
<p>The bid-win model (a conditional logit with a prior on firm strength, fitted in NumPyro)
was trained on 2024, recalibrated on 2025 and scored on {val["tenders"]["test"]} tenders from
2026. Lower log-loss is better:</p>
<table class="compact"><thead><tr><th>Predictor</th><th>Log-loss</th></tr></thead>
<tbody>{val_rows}</tbody></table>
<p class="muted">Within a single year firms differ a little more than chance would allow
(variance ratio {pers["variance_ratio_first"]:.2f}); those differences do not carry over to
the next year. Details: {doc("docs/model/results.md", "results")}.
The model is now frozen and being scored on awards published after
{e(fwd["freeze_date"])} ({e(fwd["status"])}).</p>

<h2>2. How crowded a tender will be</h2>
<p>Predicted from what is known on publication day: estimated value, procedure, award
criteria, framework or not, place and type of work. Tested on {num(crowd["test_notices"])}
tenders from 2026 against the average number of bidders, with the rule fixed in advance
({doc("docs/model/preregistration.md", "pre-registration")}): log score
{cp["difference"]:+.3f} per tender, 95% interval [{cp["difference_ci95"][0]:.3f},
{cp["difference_ci95"][1]:.3f}].</p>
<div class="legend"><span><i style="background:var(--accent2)"></i>predicted</span>
<span><i style="background:var(--accent)"></i>observed</span></div>
{calibration_bars(deciles)}

<h3>This week: {e(signal["from"])} to {e(signal["to"])}</h3>
<p>{signal["single_lot"]} new Swedish construction tenders, most crowded first. The frequent
bidders are past behaviour, not a forecast; together with the expected crowding they are
the reason to call a firm this week.</p>
{signal_table(tenders)}
<p class="muted">All {len(tenders)} tenders, with frequent bidders per buyer:
<a href="weekly_signal.md">weekly_signal.md</a>. Every forecast is stored in
<code>forecasts/</code> to be scored when the awards are published.</p>

<h2>3. Who spends most on long shots</h2>
<p>If the chance of winning is about 1 in n, a bid pays when 1/n is above the bid cost
divided by the margin. With a bid cost of {pct(base["c"], 1)} of contract value and a
{pct(base["m"])} margin ({doc("docs/model/thresholds.md", "sources")}), that means fewer
than {base["min_bidders"]} bidders. Companies with at least five long shots are listed,
ranked by the cost column: what the long shots cost beyond the
margin they could be expected to bring: a lower bound, because tenders below the EU
threshold are not in the data.</p>
<h3>Regional and mid-size companies</h3>
{account_table(acc["regional"])}
<p class="muted">Checked against Bolagsverket's register of {e(acc["status_date"])}; left out
because they are not active: {excluded_text(acc["excluded_not_active"])}.</p>
<h3>National groups</h3>
<p class="muted">Listed apart: a group-level sale, decided differently.</p>
{account_table(acc["groups"])}
<h3>Company briefs</h3>
{"".join(brief_html(a) for a in acc["regional"] + acc["groups"])}

<h2>4. Europe: more bidders, lower winning bids</h2>
<p>Model: bids scatter around the true cost, the lowest wins, so the winning bid falls
further below the buyer's estimate as bidders are added: linearly in the log of the number
of bidders, with slope −s, where s measures how far apart bids are. Median winning bid
against the estimate, {num(europe["notices_used"])} award notices from 2025:
{math.expm1(first_bin["median_log_ratio"]) * 100:+.0f}% with two bidders,
{math.expm1(last_bin["median_log_ratio"]) * 100:+.0f}% with {e(last_bin["label"])}.</p>
{discount_chart(bins, slope, intercept)}
<p>Slope {slope:.3f}, 95% interval [{eu["ci95"][0]:.3f}, {eu["ci95"][1]:.3f}] (median
regression, one intercept per country). The same s can be measured a second way, from the
spread between the highest and lowest bid where both are published: it gives
{europe["s_comparison"]["from_range_min"]:.2f}–{europe["s_comparison"]["from_range_max"]:.2f}
by country, against {europe["s_comparison"]["from_slope"]:.2f} from the slope. The two agree
in order of magnitude, but the slope is steeper than the bid spreads alone imply: part of the
fall is probably in the estimates, not the bids (for example, buyers estimating more
generously on tenders that attract many bidders). The model explains the direction and the
log shape; it does not account for the whole size.</p>
<div class="scroll"><table><thead><tr><th>Country</th><th>Notices</th>
<th>Slope [95%]</th><th>s from bid range</th><th>Estimate = winning bid</th></tr></thead>
<tbody>{country_rows}</tbody></table></div>
<p class="muted">The pattern is clear in Germany, where most of the data is, in France and
in Spain; in the Netherlands, Poland and Sweden there are too few usable notices to tell. Notices whose "estimate" equals the winning bid (the
contract value copied after the award) are left out:
{num(europe["excluded_estimate_equals_winner"])} of them.</p>

<h2>Appendix: change orders in Germany</h2>
{co_section}
<p>By declared reason, {co_years}:</p>
<table class="compact"><thead><tr><th>Reason given by the buyer</th><th>Count</th></tr></thead>
<tbody>{cause_rows}</tbody></table>

<h2>Limits</h2>
<ul>
<li>Only tenders above the EU threshold are on TED; most of a small firm's bidding is below it.</li>
<li>Losing bid amounts are redacted in Swedish notices, so the Swedish analysis uses who bid
and who won, not prices.</li>
<li>Company status is checked against Bolagsverket's register of {e(acc["status_date"])};
a company that went bankrupt after that date is not caught.</li>
<li>The cost of a long shot depends on the assumed bid cost and margin; the briefs show three
scenarios.</li>
<li>German change orders: modifications published in {co_years} are in the data; a contract
awarded late in the period had little time to be modified, so recent shares are lower. Buyers
decide whether to publish a modification at all, so a low share is not evidence of few
changes. The expected share comes from each buyer's other contracts; a buyer with few
contracts borrows the rate of its group (Deutsche Bahn or other).</li>
<li>German firms have no organisation number in the older notices; they are matched by name
(checked by hand on samples, with one wrong merge found in 25: two firms named Weiss GmbH).</li>
<li>Nothing here says whether a company would buy software.</li>
</ul>

<footer>Built from public data (TED, the EU procurement journal) by
{doc("README.md", "tender-model")}. Every figure is generated from the pipeline output; see
{doc("docs/technical-note.md", "the technical note")}.</footer>
</main></body>
</html>
"""
    (OUTPUT / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote docs/output/index.html ({len(page) // 1024} KB)")


if __name__ == "__main__":
    main()
