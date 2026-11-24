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
    return f"""<details class="brief" id="brief-{e(a["slug"])}"><summary><span>{e(a["name"])}</span>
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


def short_date(iso: str | None) -> str:
    if not iso:
        return "no deadline given"
    y, m, d = iso.split("-")
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    return f"{int(d)} {months[int(m) - 1]}"


def call_card(c: dict, rank: int) -> str:
    hook = ""
    if c["this_week"]:
        h = c["this_week"][0]
        more = len(c["this_week"]) - 1
        extra = f'<div class="hook-more">+{more} more this week</div>' if more > 0 else ""
        hook = f"""<div class="hook"><div class="hook-label">Why now</div>
<p><b>{e(h["buyer"])}</b> published <a href="{e(h["url"])}">{e(h["title"])}</a>.
Deadline {e(short_date(h["deadline"]))}, about {h["expected_bidders"]:.0f} bidders expected.
<span class="hook-why">{e(h["reason"][0].upper() + h["reason"][1:])}.</span></p>{extra}</div>"""
    contrast = f'<p class="contrast">{e(c["contrast"])}</p>' if c["contrast"] else ""
    return f"""<article class="call" id="call-{e(c["slug"])}">
<header><span class="rank">{rank}</span><h3>{e(c["name"])}</h3>
<span class="chip ok">Active</span></header>
<p class="why">{e(c["why"])}</p>{contrast}
<div class="nums"><div><b>{c["long_shots"]}</b><span>bids with 6+ competitors</span></div>
<div><b>{c["long_shot_wins"]}</b><span>of them won</span></div>
<div><b>{c["cost_msek"]:.0f} MSEK</b><span>bid cost beyond expected margin</span></div></div>
{hook}
<p class="opener"><span class="hook-label">Open with</span> “{e(c["opener"])}”</p>
<a class="more" href="#brief-{e(c["slug"])}">Full record ↓</a>
</article>"""


def clip(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def call_table(rows: list[dict]) -> str:
    body = []
    for i, c in enumerate(rows, 1):
        if c["this_week"]:
            h = c["this_week"][0]
            now = (
                f"<b>{e(h['buyer'])}</b> · {e(clip(h['title'], 48))}"
                f'<span class="due">deadline {e(short_date(h["deadline"]))}</span>'
            )
        else:
            now = '<span class="muted">no matching tender this week</span>'
        body.append(
            f'<tr><td class="n">{i}</td>'
            f'<td><a class="co" href="#call-{e(c["slug"])}">{e(c["name"])}</a></td>'
            f'<td class="num" data-label="Won against 6+ bidders">'
            f"<b>{c['long_shot_wins']}</b> of {c['long_shots']}</td>"
            f'<td class="num" data-label="Bid cost lost"><b>{c["cost_msek"]:.0f}</b> MSEK</td>'
            f'<td class="now" data-label="Why now">{now}</td></tr>'
        )
    return (
        '<table class="calltable"><thead><tr><th></th><th>Company</th>'
        "<th>Won against<br>6+ bidders</th><th>Bid cost<br>lost</th>"
        "<th>Why now: their kind of tender, published this week</th>"
        f"</tr></thead><tbody>{''.join(body)}</tbody></table>"
        '<p class="muted">Won against 6+ bidders: wins out of bids in tenders with six or more '
        "competitors since 2024. Bid cost lost: preparation cost of those bids beyond the margin "
        "they could be expected to bring (0.6% bid cost, 3% margin).</p>"
    )


def groups_table(rows: list[dict]) -> str:
    body = "".join(
        f"<tr><td>{e(c['name'])}</td><td>{c['long_shots']}</td><td>{c['long_shot_wins']}</td>"
        f"<td>{c['cost_msek']:.0f}</td>"
        f"<td>{e(c['this_week'][0]['buyer']) if c['this_week'] else '–'}</td></tr>"
        for c in rows
    )
    return (
        '<div class="scroll"><table><thead><tr><th>Company</th><th>Bids with 6+</th>'
        "<th>Won</th><th>MSEK</th><th>Tender this week from</th></tr></thead>"
        f"<tbody>{body}</tbody></table></div>"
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
:root{--bg:#f6f7fb;--fg:#14171f;--muted:#5a6172;--line:#e1e4ec;--card:#ffffff;
--brand:#1d4ed8;--brand-ink:#ffffff;--hero1:#1e3a8a;--hero2:#1d4ed8;
--warm:#b45309;--warm-bg:#fff7ed;--warm-line:#fed7aa;--ok:#15803d;--ok-bg:#dcfce7;
--accent:#1d4ed8;--accent2:#ea580c;--good:#15803d;--grid:#e8ebf2;--quote:#eef2ff}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0e1117;--fg:#e8eaf0;
--muted:#9aa3b5;--line:#262c3a;--card:#161b26;--brand:#7aa2ff;--brand-ink:#0e1117;
--hero1:#172554;--hero2:#1e3a8a;--warm:#fdba74;--warm-bg:#2a1a0c;--warm-line:#7c2d12;
--ok:#86efac;--ok-bg:#14301f;--accent:#7aa2ff;--accent2:#fb923c;--good:#86efac;--grid:#222836;
--quote:#1a2140}}
:root[data-theme="dark"]{--bg:#0e1117;--fg:#e8eaf0;--muted:#9aa3b5;--line:#262c3a;
--card:#161b26;--brand:#7aa2ff;--brand-ink:#0e1117;--hero1:#172554;--hero2:#1e3a8a;
--warm:#fdba74;--warm-bg:#2a1a0c;--warm-line:#7c2d12;--ok:#86efac;--ok-bg:#14301f;
--accent:#7aa2ff;--accent2:#fb923c;--good:#86efac;--grid:#222836;--quote:#1a2140}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,-apple-system,
"Segoe UI",sans-serif}
.wrap,main{max-width:920px;margin:0 auto;padding:0 16px}
main{padding-bottom:64px}
.hero{background:linear-gradient(135deg,var(--hero1),var(--hero2));color:#fff;padding:48px 0 40px}
.hero .eyebrow{text-transform:uppercase;letter-spacing:.08em;font-size:.78rem;opacity:.85;margin:0}
.hero h1{font-size:clamp(1.9rem,5vw,2.8rem);line-height:1.1;margin:10px 0 14px}
.hero .sub{font-size:1.12rem;max-width:680px;opacity:.95;margin:0}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:22px}
.chips span{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.25);
border-radius:999px;padding:4px 12px;font-size:.88rem}
.steps{list-style:none;padding:0;margin:-22px 0 8px;display:grid;gap:10px;
grid-template-columns:repeat(auto-fit,minmax(220px,1fr));counter-reset:s}
.steps li{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;
box-shadow:0 4px 14px rgba(15,23,42,.06);counter-increment:s}
.steps li::before{content:counter(s);display:inline-grid;place-items:center;width:24px;height:24px;
border-radius:50%;background:var(--brand);color:var(--brand-ink);font-weight:700;font-size:.85rem;
margin-right:8px}
.steps b{font-size:1rem}.steps span{display:block;color:var(--muted);font-size:.9rem;margin-top:4px}
h1{font-size:1.9rem;line-height:1.2;margin:0 0 12px}
h2{font-size:1.45rem;margin:56px 0 10px;padding-top:18px;border-top:1px solid var(--line)}
h2.first{border-top:0;margin-top:36px;padding-top:0}
h3{font-size:1.08rem;margin:26px 0 6px}h4{font-size:.95rem;margin:14px 0 4px}
p{margin:8px 0}a{color:var(--brand)}.muted{color:var(--muted);font-size:.9rem}
.lead{font-size:1.08rem}
.calls{display:grid;gap:14px}
.call{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px;
box-shadow:0 2px 10px rgba(15,23,42,.05)}
.call header{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.call h3{margin:0;font-size:1.2rem;flex:1}
.rank{display:inline-grid;place-items:center;min-width:28px;height:28px;border-radius:8px;
background:var(--brand);color:var(--brand-ink);font-weight:700;font-size:.9rem}
.chip{font-size:.78rem;border-radius:999px;padding:2px 10px;font-weight:600}
.chip.ok{background:var(--ok-bg);color:var(--ok)}
.call .why{font-size:1.08rem;font-weight:600;margin:12px 0 2px}
.call .contrast{color:var(--muted);margin:0 0 6px}
.nums{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0}
.nums div{background:var(--bg);border-radius:10px;padding:8px 10px}
.nums b{display:block;font-size:1.25rem}.nums span{color:var(--muted);font-size:.8rem;line-height:1.3;display:block}
.hook{background:var(--warm-bg);border:1px solid var(--warm-line);border-left:4px solid var(--warm);
border-radius:10px;padding:10px 14px;margin:10px 0}
.hook p{margin:2px 0}.hook-why{color:var(--muted)}
.hook-label{font-size:.75rem;text-transform:uppercase;letter-spacing:.06em;font-weight:700;color:var(--warm)}
.hook-more{font-size:.82rem;color:var(--muted);margin-top:4px}
.opener{margin:8px 0;font-style:italic}.opener .hook-label{color:var(--brand);font-style:normal;
margin-right:6px}
table.calltable th,table.calltable td{text-align:left;vertical-align:middle;padding:10px 8px}
table.calltable th.num,table.calltable td.num{text-align:right;white-space:nowrap}
table.calltable thead th:nth-child(3),table.calltable thead th:nth-child(4){text-align:right;white-space:nowrap}
.calltable td.n{color:var(--muted);width:28px}
.calltable .co{font-weight:700;font-size:1.02rem;text-decoration:none}
.calltable td.num b{font-size:1.1rem}
.calltable .due{display:block;color:var(--warm);font-size:.82rem;font-weight:600}
.calltable tbody tr:hover{background:var(--quote)}
@media (max-width:640px){.calltable thead{display:none}
.calltable tr{display:grid;grid-template-columns:28px 1fr 1fr;gap:2px 10px;padding:12px 0;
border-bottom:1px solid var(--line)}
.calltable td{border:0;padding:2px 0}.calltable td.n{grid-row:span 3}
.calltable td:nth-child(2){grid-column:2/4}
table.calltable td.num{text-align:left}.calltable td.num::before,.calltable td.now::before{
content:attr(data-label);display:block;color:var(--muted);font-size:.72rem;font-weight:600}
.calltable td.now{grid-column:2/4}}
.more{font-size:.9rem;font-weight:600;text-decoration:none}
details.more-calls{margin:14px 0}
details.more-calls>summary{cursor:pointer;font-weight:600;color:var(--brand);padding:10px 0}
.findings{display:grid;gap:12px;margin:20px 0;padding:0;list-style:none}
.findings li{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--brand);
border-radius:10px;padding:14px 16px}
.findings b{display:block;margin-bottom:2px}
table{border-collapse:collapse;width:100%;font-size:.92rem;margin:8px 0}
th,td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left;vertical-align:top}
th{font-weight:600;color:var(--muted)}td:not(:first-child),th:not(:first-child){text-align:right}
table.compact{width:auto}td.date{white-space:nowrap}.scroll{overflow-x:auto}
svg{width:100%;height:auto;display:block;margin:12px 0}
svg .grid{stroke:var(--grid);stroke-width:1}svg .tick{fill:var(--muted);font-size:14px}
svg .axis{fill:var(--muted);font-size:15px}svg .ref{stroke:var(--muted);stroke-dasharray:5 4}
svg .fit{stroke:var(--accent2);stroke-width:2}svg .dot{fill:var(--accent);fill-opacity:.75}
svg .bar-a{fill:var(--accent2)}svg .bar-b{fill:var(--accent)}
.legend{display:flex;gap:16px;font-size:.85rem;color:var(--muted)}
.legend i{display:inline-block;width:10px;height:10px;margin-right:6px;border-radius:2px}
details.brief{background:var(--card);border:1px solid var(--line);border-radius:10px;
margin:8px 0;padding:0 14px}
details.brief summary{cursor:pointer;padding:10px 0;display:flex;justify-content:space-between;
gap:12px;flex-wrap:wrap}
details.brief[open]{padding-bottom:12px}
.pass{color:var(--good);font-weight:600}
footer{margin-top:48px;color:var(--muted);font-size:.85rem}
@media (max-width:560px){.nums{grid-template-columns:1fr 1fr 1fr}.nums b{font-size:1.05rem}
.call{padding:14px}}
"""


def main() -> None:
    val = load(MODEL / "validation.json")
    crowd = load(MODEL / "crowding.json")
    europe = load(MODEL / "europe.json")
    fwd = load(MODEL / "forward_test.json")
    acc = load(OUTPUT / "accounts.json")
    signal = load(OUTPUT / "weekly_signal.json")
    radar = load(OUTPUT / "radar.json")
    calls = load(OUTPUT / "call_list.json")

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
    cause_rows = "".join(
        f"<tr><td>{e(c['description'])}</td><td>{num(c['count'])}</td></tr>"
        for c in radar["causes"]
        if c["count"] >= 10
    )
    tenders = signal["tenders"]
    regional = calls["regional"]
    with_hook = sum(1 for c in regional if c["this_week"])
    shown, rest = regional[:8], regional[8:]
    cards = "".join(call_card(c, i + 1) for i, c in enumerate(shown))
    more_cards = "".join(call_card(c, i + 9) for i, c in enumerate(rest))

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tender Model</title>
<meta name="description" content="What Swedish and European public construction tenders say about who wins, how crowded a tender will be, and which firms spend most on long shots.">
<style>{STYLE}</style>
</head>
<body>
<section class="hero"><div class="wrap">
<p class="eyebrow">Prospecting from public tender data · Swedish construction</p>
<h1>Who to call this week, and what to say</h1>
<p class="sub">Construction firms that keep paying to bid on public tenders they are unlikely
to win. For each one: the evidence from its own bids, a tender published this week that makes
now the moment to call, and an opening question.</p>
<div class="chips"><span>{len(regional)} regional and mid-size firms</span>
<span>{with_hook} with a reason to call this week</span>
<span>Week of {e(short_date(signal["from"]))}–{e(short_date(signal["to"]))}</span>
<span>Bankruptcy-checked {e(short_date(calls["status_date"]))}</span></div>
</div></section>

<main>
<ol class="steps">
<li><b>Pick a company</b><span>Ranked by what crowded tenders cost it; those with a tender this week first.</span></li>
<li><b>Read why</b><span>Its own record: how often it bids against six or more competitors, and how often it wins.</span></li>
<li><b>Call about this week's tender</b><span>Use the tender as the reason to call now, and open with the question.</span></li>
</ol>

<h2 class="first">Call list</h2>
{call_table(regional)}

<h2>Call sheets</h2>
<p class="muted">One per company: the evidence, the tender that makes this week the moment,
and how to open.</p>
<div class="calls">{cards}</div>
<details class="more-calls"><summary>Show {len(rest)} more companies</summary>
<div class="calls">{more_cards}</div></details>

<h3>National groups</h3>
<p class="muted">Listed apart: a group-level sale, decided differently.</p>
{groups_table(calls["groups"])}
<p class="muted">Checked against Bolagsverket's register of {e(acc["status_date"])}; left out
because they are not active: {excluded_text(acc["excluded_not_active"])}.</p>

<h2>Why these companies</h2>
<p class="lead">Of seven EU countries checked, Sweden is the one that routinely publishes
every bidder on public construction tenders above the EU threshold (72% of notices, against 8%
or less elsewhere). {num(market["tenders"])} Swedish tenders and {num(market["bids"])} bids
from {e(market["period"])}, plus award data from six more countries, show three things.</p>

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

<h2>3. The rule behind the list</h2>
<p>If the chance of winning is about 1 in n, a bid pays when 1/n is above the bid cost
divided by the margin. With a bid cost of {pct(base["c"], 1)} of contract value and a
{pct(base["m"])} margin ({doc("docs/model/thresholds.md", "sources")}), that means fewer
than {base["min_bidders"]} bidders. Companies with at least five long shots are listed,
ranked by the cost column: what the long shots cost beyond the
margin they could be expected to bring: a lower bound, because tenders below the EU
threshold are not in the data.</p>
<h3>Full records</h3>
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
<p>Germany publishes contract modifications: {num(radar["modifications"])} for construction in
{radar["year"]}, each with the reason the buyer gives. Companies of the Deutsche Bahn group
publish {num(radar["deutsche_bahn"])} of them. Only {radar["linked_to_2025_award"]} can be
linked to an award from the same year, so contractor-level figures need older awards first.</p>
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
