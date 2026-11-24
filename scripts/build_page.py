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
    """Full record of one company, short: bullets and one small table."""
    ls, loss = a["long_shots"], a["expected_loss_sek"]
    rows = "".join(
        f"<tr><td>{e(k)}</td><td>{b['bids']}</td><td>{b['wins']}</td></tr>"
        for k, b in a["bands"].items()
        if b["bids"]
    )
    buyers = ", ".join(f"{e(b['buyer'])} ({b['bids']})" for b in a["top_buyers"])
    comps = ", ".join(f"{e(c['name'])} ({c['times']})" for c in a["competitors"][:3])
    recent = "".join(
        f'<li><a href="{e(r["url"])}">{e(r["buyer"])}</a>, {e(r["date"] or "")}: '
        f"{r['bidders']} bidders, {'won' if r['won'] else 'lost'}</li>"
        for r in a["recent_long_shots"]
    )
    org = f" · org. nr {e(a['org_id'])}" if a["org_id"] else ""
    return f"""<details class="brief" id="brief-{e(a["slug"])}"><summary><span>{e(a["name"])}</span>
<span class="muted">{a["bids"]} tenders · won {a["wins"]} · {ls["bids"]} against 6+ bidders</span></summary>
<p class="muted">{e(a["segment"])}{org}</p>
<ul>
<li>Bid cost not earned back: <b>≈{loss["base"] / 1e6:.0f} MSEK</b>
({loss["optimistic"] / 1e6:.0f}–{loss["conservative"] / 1e6:.0f} under other assumptions)</li>
<li>Buyers they bid for most: {buyers}</li>
<li>Competitors met most: {comps}</li>
</ul>
<table class="compact"><thead><tr><th>Bidders</th><th>Bids</th><th>Wins</th></tr></thead>
<tbody>{rows}</tbody></table>
<h4>Recent tenders with 6+ bidders</h4><ul>{recent}</ul>
</details>"""


def short_date(iso: str | None) -> str:
    if not iso:
        return "no deadline given"
    y, m, d = iso.split("-")
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    return f"{int(d)} {months[int(m) - 1]}"


CLASS_LABEL = {"hot": "Hot", "warm": "Warm", "cold": "Cold"}


def emphasise(text: str) -> str:
    """Bold the figures a skimming reader needs: tender counts and losses."""
    import re

    out = e(text)
    out = re.sub(r"^(\d+ public tenders)", r"<b>\1</b>", out)
    return re.sub(r"(lost \d+)", r"<b>\1</b>", out)


def co(name: str) -> str:
    """Company and buyer names in italics, so they stand apart from the text."""
    return f'<i class="co">{e(name)}</i>'


def pct_range(lo: float, hi: float) -> str:
    """ "0.8–1.5%" below 10%, "12–24%" above."""
    f = ".1%" if hi < 0.10 else ".0%"
    return f"{lo:{f}}–{hi:{f}}".replace("%–", "–")


def avg_sup(text: str) -> str:
    return f'<sup class="avg">{text}</sup>'


def chance_dot(p: float) -> str:
    level = "high" if p >= 0.20 else "mid"
    return f'<span class="dot {level}"></span><b>{p:.0%}</b>'


def lead_name(c: dict, briefs: set[str]) -> str:
    slug = c.get("record", {}).get("slug", c["slug"])
    if slug in briefs:
        return f'<a href="#brief-{e(slug)}">{e(c["name"])}</a>'
    return e(c["name"])


def lead_table(rows: list[dict], m: dict, briefs: set[str]) -> str:
    from tender_model.calls import times_avg, tone_vs_avg

    body = []
    for c in rows:
        k1 = tone_vs_avg(c["per_year"], m["tenders_per_year"], True, relative=True)
        k2 = tone_vs_avg(c["loss_rate"], m["loss_rate"], False, relative=False)
        mult = times_avg(c["per_year"], m["tenders_per_year"])
        why = [
            f"<li><b>{c['per_year']:.0f}</b> tenders/yr "
            + (f'(<b class="{k1}">{mult}</b> avg)' if mult != "~" else "(≈ avg)")
            + "</li>",
            f'<li><b class="{k2}">{c["loss_rate"]:.0%}</b> lost'
            + avg_sup(f"avg {m['loss_rate']:.0%}")
            + "</li>",
        ]
        for label, side, avg in (
            ("≤5 bids", c["few"], m["win_rate_few"]),
            ("6+ bids", c["crowded"], m["win_rate_crowded"]),
        ):
            if side["rate"] is None:
                continue
            k = tone_vs_avg(side["rate"], avg, True, relative=False)
            why.append(
                f'<li>{label} → <b class="{k}">{side["rate"]:.0%}</b> win rate'
                + avg_sup(f"avg {avg:.0%}")
                + "</li>"
            )
        kq = tone_vs_avg(c["quality_share"], m["quality_share"], True, relative=False)
        why.append(
            f'<li><b class="{kq}">{c["quality_share"]:.0%}</b> of bids scored on quality'
            + avg_sup(f"avg {m['quality_share']:.0%}")
            + "</li>"
        )
        lc = c["lost_cost"]
        if lc and lc["high_msek"] >= 1:
            if lc["share_low"] is not None:

                def tone(x: float) -> str:
                    if x > m["share_high"]:
                        return "bad"
                    return "warn" if x >= m["share_low"] else "good"

                f = ".1%" if lc["share_high"] < 0.10 else ".0%"
                lo, hi = lc["share_low"], lc["share_high"]
                share = (
                    f' (<b class="{tone(lo)}">{format(lo, f).rstrip("%")}</b>-'
                    f'<b class="{tone(hi)}">{hi:{f}}</b> of value won)'
                )
            else:
                share = " (no wins)"
            why.append(
                f"<li>Lost bid cost: <b>{lc['low_msek']:.0f}–{lc['high_msek']:.0f}</b> MSEK"
                + share
                + "</li>"
            )
        n = c["now"]
        if n:
            dates = e(short_date(n["published"])) + (
                f", due {e(short_date(n['deadline']))}" if n["deadline"] else ""
            )
            kf = tone_vs_avg(n["their_rate"] or 0, n["avg_rate"], True, relative=False)
            items = [f'<li>New <a href="{e(n["url"])}">{co(n["buyer"])} tender</a> ({dates})</li>']
            if n["buyer_bids"]:
                kb = tone_vs_avg(n["buyer_bids"], n["buyer_avg_bids"] or 1, True, relative=True)
                items.append(
                    f'<li><b class="{kb}">{n["buyer_bids"]}</b> earlier '
                    f"{'bid' if n['buyer_bids'] == 1 else 'bids'} for this buyer"
                    + avg_sup(f"avg {round(n['buyer_avg_bids'])}")
                    + f" ({n['buyer_wins']} won)</li>"
                )
            items += [
                f"<li>Bidding chance: {chance_dot(n['chance'])}</li>",
                f"<li>Forecast: <b>~{max(2, round(n['expected_bidders']))} bids</b> → "
                f'<b class="{kf}">{(n["their_rate"] or 0):.0%}</b> win rate</li>',
            ]
            if n["rival"]:
                r = n["rival"]
                items.append(
                    f"<li>{co(r['name'])} (beat them {r['times']}×) may bid too: "
                    f"{chance_dot(r['chance'])}</li>"
                )
            now = f"<ul>{''.join(items)}</ul>"
        else:
            now = '<span class="quiet">No new tender they may bid on.</span>'
        if any(a["key"] == "just_won" for a in c["angles"]):
            w = c["last_win"]
            won = f'<li>Won <a href="{e(w["url"])}">a contract</a> ({e(w["date_text"])})</li>'
            now = f"<ul>{won}{now[4:]}" if now.startswith("<ul>") else f"<ul>{won}</ul>"
        if c["angles"]:
            shown, rest = c["angles"][:3], c["angles"][3:]
            parts = []
            for a in shown:
                fact = e(a["fact"])
                if a.get("url"):
                    fact = fact.replace("a contract", f'<a href="{e(a["url"])}">a contract</a>', 1)
                parts.append(
                    f'<div class="ang"><b class="angle-title">{e(a["title"])}</b>'
                    f'<span class="fact">{fact}</span>'
                    f'<span class="offer">{e(a["offer"])}</span></div>'
                )
            angle = "".join(parts)
            if rest:
                angle += (
                    '<span class="also">Also: '
                    + " · ".join(e(a["title"]) for a in rest)
                    + "</span>"
                )
        else:
            angle = ""
        body.append(
            f'<tr class="{c["class"]}">'
            f'<td class="lead">{lead_name(c, briefs)}'
            f'<span class="badge {c["class"]}">{CLASS_LABEL[c["class"]]}</span></td>'
            f'<td data-label="Why they are a lead"><ul>{"".join(why)}</ul></td>'
            f'<td data-label="Why now">{now}</td>'
            f'<td data-label="Angle" class="angle">{angle}</td></tr>'
        )
    return (
        '<table class="leads"><colgroup><col class="c-lead"><col class="c-why">'
        '<col class="c-now"><col class="c-say"></colgroup><thead><tr><th>Lead</th>'
        "<th>Why they are a lead</th><th>Why now</th><th>Angle</th></tr></thead>"
        f"<tbody>{''.join(body)}</tbody></table>"
    )


def groups_table(rows: list[dict]) -> str:
    body = "".join(
        f"<tr><td>{e(c['name'])}</td><td>{c['per_year']:.0f}</td><td>{c['loss_rate']:.0%}</td>"
        f"<td>{(c['lost_cost'] or {}).get('low_msek', 0):.0f}–"
        f"{(c['lost_cost'] or {}).get('high_msek', 0):.0f}</td></tr>"
        for c in rows
    )
    return (
        '<div class="scroll"><table><thead><tr><th>Company</th><th>Tenders a year</th>'
        "<th>Lost</th><th>Est. bid cost on lost tenders, MSEK</th></tr></thead>"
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
:root{--bg:#fffaf0;--paper:#fffefa;--fg:#262626;--muted:#616161;--quiet:#9b9691;
--line:#d7d2c8;--navy:#0a142d;--red:#ff1e00;--blue:#0099ff;--cream:#f5f0e6;
--card:#fffefa;--brand:#0a142d;--accent:#0099ff;--accent2:#ff1e00;--good:#0a7a4f;
--grid:#e6e1d7;--warm:#ff1e00;--quote:#f5f0e6}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0a142d;--paper:#0e1a38;
--fg:#f5f0e6;--muted:#c8c3b9;--quiet:#9b9691;--line:#26345a;--cream:#14204a;--card:#0e1a38;
--brand:#f5f0e6;--accent:#4db8ff;--grid:#1d2a52;--quote:#14204a;--navy:#f5f0e6;--good:#5fd3a0}}
:root[data-theme="dark"]{--bg:#0a142d;--paper:#0e1a38;--fg:#f5f0e6;--muted:#c8c3b9;
--quiet:#9b9691;--line:#26345a;--cream:#14204a;--card:#0e1a38;--brand:#f5f0e6;--accent:#4db8ff;
--grid:#1d2a52;--quote:#14204a;--navy:#f5f0e6;--good:#5fd3a0}
*{box-sizing:border-box}
html{font-size:22.5px}
body{margin:0;background:var(--bg);color:var(--fg);
font:1rem/1.5 Geist,system-ui,-apple-system,"Segoe UI",sans-serif}
h1,h2,h3,h4,.bar,.badge,th,.legend{font-family:Tektur,Geist,system-ui,sans-serif}
a{color:var(--fg);text-decoration-color:var(--red);text-underline-offset:3px}
.frame{width:min(94vw,1800px);margin:0 auto;border-left:1px solid var(--line);
border-right:1px solid var(--line)}
.bar{display:flex;align-items:center;gap:9px;padding:13px 22px;border-bottom:1px solid var(--line);
font-size:.95rem}
.bar .mark{width:13px;height:13px;background:var(--red);transform:skewY(-20deg)}
.bar .week{margin-left:auto;color:var(--muted);text-align:right}
.title{padding:36px 22px 25px;border-bottom:1px solid var(--line)}
.title h1{font-size:clamp(2.2rem,6vw,3.6rem);line-height:1;margin:0 0 13px;font-weight:600;
letter-spacing:-.01em}
.title p.one{white-space:nowrap;overflow-wrap:normal;max-width:none}
.key{display:grid;grid-template-columns:auto 1fr;gap:9px 14px;margin:20px 0 0;align-items:center;
font-size:1.05rem}
.key dt{margin:0}.key dd{margin:0}.key .badge{font-size:.95rem;padding:4px 11px}
.title p{margin:0;max-width:810px;font-size:1.08rem;color:var(--muted)}
.list{padding:7px 22px 25px}
table.leads{width:100%;border-collapse:collapse;margin:7px 0 13px;font-size:.98rem;
table-layout:fixed}
table.leads .c-lead{width:15%}table.leads .c-why{width:28%}table.leads .c-now{width:30%}
table.leads .c-say{width:27%}
table.leads ul{margin:0;padding-left:1.1em}table.leads li{margin:0 0 .25em}
.bad{color:var(--red)}.good{color:var(--good)}.warn{color:#e0a100}
sup.avg{font-size:.62em;color:var(--quiet);margin-left:.3em;vertical-align:.7em;font-weight:400;
white-space:nowrap}
sup.avg b{font-weight:600}
.dot{display:inline-block;width:.62em;height:.62em;border-radius:50%;margin:0 .3em 0 .1em;
vertical-align:.05em}
.dot.high{background:var(--good)}.dot.mid{background:#e0a100}
.title p.keynote{font-size:.72rem;color:var(--muted);margin-top:9px;max-width:none}
.title p.keynote + p.keynote{margin-top:2px}
table.leads td.angle{font-weight:400}
.angle-title{display:block;font-weight:600;margin-bottom:4px}
.also{display:block;margin-top:7px;font-size:.78rem;color:var(--quiet)}
.angle .fact,.angle .offer{display:block}.ang + .ang{margin-top:14px}.angle .offer{margin-top:4px;color:var(--muted)}
.cold-list{font-size:.85rem;color:var(--muted);margin:4px 0 13px}
i.co{font-style:italic;font-family:Geist,system-ui,sans-serif}
table.leads td.lead .badge{display:block;width:fit-content;margin:7px 0 0 1px}

table.leads td b{font-weight:600}
.fc{display:block;margin-top:4px;font-weight:600}
.fc.crowded{color:var(--red)}.fc.good{color:var(--good)}.fc.average{color:var(--fg)}
table.leads th{font-weight:500;font-size:.85rem;color:var(--muted);text-align:left;
padding:11px 9px;border-bottom:1px solid var(--fg)}
table.leads td{padding:13px 9px;border-bottom:1px solid var(--line);vertical-align:top;
text-align:left}
table.leads td.lead{font-family:Tektur,Geist,sans-serif;font-weight:600;font-size:1.02rem;
overflow-wrap:anywhere;padding-right:14px}
table.leads td.lead a{text-decoration:none}
table.leads td.lead a:hover{color:var(--red)}
table.leads tr.cold td{color:var(--muted)}
.quiet{color:var(--quiet)}
.badge{display:inline-block;font-size:.75rem;font-weight:600;letter-spacing:.06em;
text-transform:uppercase;padding:3px 7px;border-radius:3px;line-height:1.3}
.badge.hot{background:var(--red);color:#fff}
.badge.warm{background:var(--navy);color:var(--bg)}
.badge.cold{border:1px solid var(--quiet);color:var(--quiet)}
.legend{display:flex;flex-wrap:wrap;align-items:center;gap:5px 9px;font-size:.85rem;
color:var(--muted);margin:5px 0}
.legend .badge{margin-left:7px}.legend .badge:first-child{margin-left:0}
.title p.legend{max-width:none;font-family:Geist,system-ui,sans-serif;font-size:.68rem;
color:var(--muted);margin-top:16px}
.note{font-size:.82rem;color:var(--quiet);margin:7px 0 0}.note p{margin:2px 0}
main{width:min(94vw,1800px);margin:0 auto;padding:0 22px 58px;border-left:1px solid var(--line);
border-right:1px solid var(--line)}
h2{font-size:1.5rem;font-weight:600;margin:0 -24px 9px;padding:25px 22px 0;
border-top:1px solid var(--line)}
h3{font-size:1.1rem;font-weight:600;margin:23px 0 5px}h4{font-size:.95rem;margin:13px 0 4px}
p{margin:7px 0}.muted{color:var(--muted);font-size:.9rem}
.lead{font-size:1.05rem}
.findings{display:grid;gap:9px;margin:16px 0;padding:0;list-style:none}
.findings li{background:var(--paper);border:1px solid var(--line);border-left:3px solid var(--red);
padding:13px 14px}
.findings b{display:block;margin-bottom:2px}
table{border-collapse:collapse;width:100%;font-size:.92rem;margin:7px 0}
th,td{border-bottom:1px solid var(--line);padding:6px 7px;text-align:left;vertical-align:top}
th{font-weight:500;color:var(--muted)}td:not(:first-child),th:not(:first-child){text-align:right}
table.compact{width:auto}td.date{white-space:nowrap}.scroll{overflow-x:auto}
svg{width:100%;max-width:778px;height:auto;display:block;margin:14px auto}
main .legend{justify-content:center}
svg .grid{stroke:var(--grid);stroke-width:1}svg .tick{fill:var(--muted);font-size:13px}
svg .axis{fill:var(--muted);font-size:14px}svg .ref{stroke:var(--muted);stroke-dasharray:5 4}
svg .fit{stroke:var(--accent2);stroke-width:2}svg .dot{fill:var(--accent);fill-opacity:.8}
svg .bar-a{fill:var(--accent2)}svg .bar-b{fill:var(--accent)}
details.brief{background:var(--paper);border:1px solid var(--line);margin:7px 0;padding:0 13px}
details.brief summary{cursor:pointer;padding:9px 0;display:flex;justify-content:space-between;
gap:11px;flex-wrap:wrap;font-family:Tektur,Geist,sans-serif}
details.brief[open]{padding-bottom:11px}
details.brief:target{outline:2px solid var(--red)}
.pass{color:var(--good);font-weight:600}
footer{margin-top:43px;color:var(--muted);font-size:.85rem}
@media (max-width:648px){.title p.one{white-space:normal}table.leads thead{display:none}
table.leads tr{display:block;padding:13px 0;border-bottom:1px solid var(--line)}
table.leads td{display:block;border:0;padding:3px 0}
table.leads{table-layout:auto}table.leads colgroup{display:none}
table.leads td.lead{display:inline-block;margin-right:7px}

table.leads td[data-label]::before{content:attr(data-label);display:block;font-family:Tektur,sans-serif;
font-size:.72rem;color:var(--quiet);text-transform:uppercase;letter-spacing:.05em;margin-top:5px}
.title,.list,.bar{padding-left:14px;padding-right:14px}main{padding:0 14px 43px}
h2{margin:0 -16px 9px;padding:22px 14px 0}}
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

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lead Classification</title>
<meta name="description" content="What Swedish and European public construction tenders say about who wins, how crowded a tender will be, and which firms spend most on long shots.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Tektur:wght@400;500;600;700&family=Geist:wght@400;500;600&display=swap" rel="stylesheet">
<style>{STYLE}</style>
</head>
<body>
<div class="frame">
<header class="bar"><span class="mark"></span><span>tender-model</span>
<span class="week">Week of {e(short_date(signal["from"]))} – {e(short_date(signal["to"]))}</span></header>

<section class="title">
<h1>Lead classification</h1>
<dl class="key">
<dt><span class="badge hot">Hot</span></dt><dd>Just won · long shot · known buyer (on a new tender they will likely bid on)</dd>
<dt><span class="badge warm">Warm</span></dt><dd>Good odds ahead · winning less this year · busy year · many lost bids · high volume</dd>
<dt><span class="badge cold">Cold</span></dt><dd>Any of these angles, but under ~8 tenders a year</dd>
</dl>
<p class="keynote"><b>Bidding chance:</b> <span class="dot high"></span>20%+ <span class="dot mid"></span>10–20%
<span class="quiet">(a random company: 0.2%)</span></p>
<p class="keynote"><b>Lost bid cost:</b> industry rate 0.5–1% of their median contract; as a share of value won: green under 2%, orange 2-5%, red above 5% (more than contractors usually earn)</p>
<p class="keynote"><b>Scored on quality:</b> awarded for quality (method, organisation…) instead of lowest price</p>
</section>

<section class="list">
{lead_table(regional, calls["market"], {c["record"]["slug"] for c in regional})}

</section>
</div>

<main>
<h2 id="why">Why these companies</h2>
<p class="muted">The lead list: Swedish public construction tenders above the EU threshold since
January 2024, where every bidder is published. Averages are over the {calls["market"]["companies"]}
companies with 5+ bids. A strong lead prices 1.5× the average tenders a year (about 8) and has at
least one angle. Bidding chance tested on late 2026 (AUC {calls["propensity_test"]["auc_table"]:.2f});
bid forecast on 1,020 tenders. Bankruptcy-checked {e(short_date(calls["status_date"]))}.</p>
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
<h3>National groups</h3>
<p class="muted">Listed apart: a group-level sale, decided differently.</p>
{groups_table(calls["groups"])}
<p class="muted">Left out because not active in Bolagsverket's register:
{excluded_text(acc["excluded_not_active"])}.</p>
<h3>Full records</h3>
{"".join(brief_html(c["record"]) for c in regional)}
{"".join(brief_html(a) for a in acc["groups"])}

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
    # No en or em dashes anywhere on the page: plain hyphens.
    page = page.replace("–", "-").replace("—", "-")
    (OUTPUT / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote docs/output/index.html ({len(page) // 1024} KB)")


if __name__ == "__main__":
    main()
