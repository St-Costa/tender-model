"""Static page builder (Day 7): one self-contained HTML file, no JS, no CDN.

Reads the git-tracked JSON outputs (accounts, briefs are inlined from
accounts.json; europe, radar, weekly_signal, validation, hierarchical)
and writes docs/output/index.html. Dependency-free SVG charts, every
figure traced to its JSON source. Regenerate + serve (e.g. Tailscale
funnel on the output dir) — no build step, runs unattended.

Usage:
    uv run python scripts/build_page.py
"""

from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "output"


def load(name: str):
    p = OUT_DIR / name
    return json.loads(p.read_text()) if p.exists() else None


def esc(x) -> str:
    return html.escape(str(x))


def svg_bars(items: list[tuple[str, float]], width: int = 520, bar_h: int = 18) -> str:
    """Horizontal bars; items = (label, value in percent)."""
    if not items:
        return "<p>n/a</p>"
    mx = max(v for _, v in items) or 1.0
    h = len(items) * (bar_h + 6) + 10
    parts = [f'<svg width="{width}" height="{h}" role="img">']
    for i, (label, v) in enumerate(items):
        y = 5 + i * (bar_h + 6)
        bw = max(2, int((width - 220) * v / mx))
        parts.append(f'<text x="0" y="{y + 13}" font-size="12">{esc(label)}</text>')
        parts.append(f'<rect x="210" y="{y}" width="{bw}" height="{bar_h}" fill="#2563eb"/>')
        parts.append(f'<text x="{215 + bw}" y="{y + 13}" font-size="12">{v:.1f}%</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_calibration(bins: list[dict]) -> str:
    """Predicted vs empirical per bin, 300x300 square + diagonal."""
    s = 300
    pts = []
    for b in bins:
        x = b["mean_pred"] * s
        y = s - b["empirical"] * s
        pts.append(
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="6" fill="#2563eb">'
            f"<title>n={b['n_bids']}</title></circle>"
        )
    return (
        f'<svg width="{s}" height="{s}" role="img">'
        f'<rect x="0" y="0" width="{s}" height="{s}" fill="none" stroke="#999"/>'
        f'<line x1="0" y1="{s}" x2="{s}" y2="0" stroke="#999" stroke-dasharray="4"/>'
        + "\n".join(pts)
        + "</svg>"
    )


def main() -> None:
    accounts = load("accounts.json") or []
    europe = load("europe.json") or {}
    radar = load("radar.json") or {}
    signal = load("weekly_signal.json") or {}
    validation = load("validation.json") or {}
    hier = load("hierarchical.json") or {}

    sigma_items = [
        (c, (v.get("sigma_median") or 0) * 100)
        for c, v in (europe.get("countries") or {}).items()
        if v.get("sigma_median")
    ]
    sigma_items.sort(key=lambda kv: -kv[1])
    pooled = europe.get("pooled_slope") or {}

    acc_rows = "\n".join(
        "<tr><td>{f}</td><td>{b}</td><td>{w}</td><td>{e}</td>"
        "<td>{low} ({lw})</td><td>{c:.1f}</td><td>{comp}</td></tr>".format(
            f=esc(r["firm"]), b=r["bids"], w=r["wins"], e=r["expected"],
            low=r["below20"], lw=r["below20_won"], c=r["avoidable_base"] / 1e6,
            comp=esc(", ".join(f"{n} ({k})" for n, k in r["competitors"][:3])),
        )
        for r in accounts
    )
    sig_rows = "\n".join(
        f"<tr><td>{esc(o['firm'])}</td><td>{esc(o['tender'])}</td>"
        f"<td>{esc(o['buyer'])}</td><td>{o['p_exante']:.1%}</td></tr>"
        for o in (signal.get("top") or [])[:20]
    )
    briefs = "\n".join(
        f"<section><h3>{esc(r['firm'])}</h3>"
        f"<p>Bids {r['bids']}, wins {r['wins']}, expected {r['expected']}; "
        f"below 20%: {r['below20']} ({r['below20_won']} won); "
        f"avoidable base {r['avoidable_base']/1e6:.1f} MSEK; "
        f"sensitivity {esc(str(r['sensitivity']))}.</p>"
        f"<p>Usually against: {esc(', '.join(f'{n} ({k})' for n, k in r['competitors']))}.</p>"
        + "".join(
            f"<p>p={e['p']:.0%} {esc(e['id'])} {esc(e['buyer'] or '')} "
            f"{e['n']} bidders <a href=\"{esc(e['url'])}\">TED</a></p>"
            for e in r.get("examples", r.get("ex", []))[:3] if isinstance(e, dict) and "p" in e
        )
        + "</section>"
        for r in accounts
    )
    # brief examples may use key "examples" in older runs; support both
    hier_top = "\n".join(
        f"<tr><td>{esc(r['firm'])}</td><td>{r['bids']}</td>"
        f"<td>{r['mean']:+.2f} ± {r['sd']:.2f}</td></tr>"
        for r in (hier.get("firms") or [])[:15]
    )
    style = (
        "body{font-family:sans-serif;max-width:900px;margin:auto;padding:1em}"
        "table{border-collapse:collapse}"
        "td,th{border:1px solid #ccc;padding:4px 8px;text-align:left}"
        "section{border-top:1px solid #ddd;margin-top:1em}"
    )
    m_ll = validation.get("model", {}).get("logloss")
    u_ll = validation.get("uniform", {}).get("logloss")
    head = (
        "<tr><th>Firm</th><th>Bids</th><th>Wins</th><th>Exp</th>"
        "<th>&lt;20% (won)</th><th>MSEK</th><th>Vs</th></tr>"
    )

    page = f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>tender-model — who to call, why, when</title>
<style>{style}</style>
</head>
<body>
<h1>Which companies lose the most effort on tenders they could not win</h1>
<p><strong>Limits, read first:</strong> no out-of-sample edge yet
(model {m_ll} vs 1/n {u_ll});
briefs are descriptive in-sample fits; bankruptcy gate unchecked;
avoidable cost is a lower bound (above-threshold TED only).
Europe pooled slope {pooled.get('slope')} (n={pooled.get('n')}).</p>

<h2>Account list (Sweden, top {len(accounts)})</h2>
<table>{head}
{acc_rows}</table>

<h2>Strength with interval (hierarchical, top 15)</h2>
<table><tr><th>Firm</th><th>Bids</th><th>θ ± sd</th></tr>{hier_top}</table>

<h2>Calibration (feature model, test 2026)</h2>
{svg_calibration(validation.get('reliability', []))}

<h2>Europe: dispersion by country (σ̂ median)</h2>
{svg_bars(sigma_items)}

<h2>Variant radar (Germany 2025, demo)</h2>
<p>{radar.get('modifications')} modifications, {radar.get('linked_to_2025')} linked
({(radar.get('linked_to_2025') or 0) / max(1, radar.get('modifications') or 1):.1%}),
median value {(radar.get('median_value') or 0)/1e6:.2f} MEUR.
Causes: {esc(radar.get('by_cause'))}.</p>

<h2>Weekly signal (demo)</h2>
<table><tr><th>Firm</th><th>Tender</th><th>Buyer</th><th>P</th></tr>{sig_rows}</table>

<h2>Account briefs</h2>
{briefs}
</body>
</html>"""
    (OUT_DIR / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote index.html ({len(page)//1024} KB)")


if __name__ == "__main__":
    main()
