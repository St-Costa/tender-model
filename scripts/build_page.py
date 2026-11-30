"""Build the project page: one self-contained HTML file, no CDN.

One small inline script opens a lead's full record when its row is clicked
(without JavaScript, the lead's name still links to the record).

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

from page_change_orders import change_order_section
from page_corrections import corrections_section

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


def bid_cost_range(market: dict) -> str:
    """The bid-cost range of the lead list, e.g. "0.4-1%": one range on the page."""
    return f"{market['bid_cost_low'] * 100:g}-{market['bid_cost_high'] * 100:g}%"


def doc(path: str, label: str) -> str:
    return f'<a href="{REPO}{path}">{e(label)}</a>'


# --- charts -----------------------------------------------------------------


def scatter_wins(points: list[dict]) -> str:
    """Actual wins against wins if every tender were a lottery, one dot per company."""
    w, h, pad, left = 560, 400, 56, 64
    top = math.ceil(max(max(p["wins"], p["expected"]) for p in points) / 10) * 10
    sx = lambda v: left + (w - left - 16) * v / top  # noqa: E731
    sy = lambda v: h - pad - (h - pad - 16) * v / top  # noqa: E731
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="sc-t">',
        '<title id="sc-t">Actual wins against wins if every tender were a lottery</title>',
        # Shade the two halves so "above the line" reads at a glance.
        f'<polygon class="zone up" points="{sx(0)},{sy(0)} {sx(0)},{sy(top)} {sx(top)},{sy(top)}"/>',
        f'<polygon class="zone down" points="{sx(0)},{sy(0)} {sx(top)},{sy(0)} {sx(top)},{sy(top)}"/>',
    ]
    for t in range(0, top + 1, 10):
        parts.append(
            f'<text class="tick" x="{left - 8}" y="{sy(t) + 5}" text-anchor="end">{t}</text>'
            f'<text class="tick" x="{sx(t)}" y="{h - pad + 22}" text-anchor="middle">{t}</text>'
        )
    parts.append(
        f'<line class="ref" x1="{sx(0)}" y1="{sy(0)}" x2="{sx(top)}" y2="{sy(top)}"/>'
        f'<text class="zone-lab" x="{sx(top * 0.04)}" y="{sy(top * 0.93)}">WON MORE THAN RANDOM</text>'
        f'<circle class="dot" cx="{sx(top * 0.05)}" cy="{sy(top * 0.84)}" r="5"/>'
        f'<text class="line-lab" x="{sx(top * 0.05) + 10}" y="{sy(top * 0.84) + 5}">one company</text>'
        f'<text class="zone-lab" x="{sx(top * 0.97)}" y="{sy(top * 0.05)}" text-anchor="end">'
        "WON LESS THAN RANDOM</text>"
        f'<text class="line-lab" x="{sx(top * 0.62)}" y="{sy(top * 0.62) - 10}" '
        f'transform="rotate(-36 {sx(top * 0.62)} {sy(top * 0.62) - 10})">exactly random</text>'
    )
    for p in points:
        parts.append(
            f'<circle class="dot" cx="{sx(p["expected"]):.1f}" cy="{sy(p["wins"]):.1f}" r="5">'
            f"<title>{e(p['name'])}: {p['wins']} win{'' if p['wins'] == 1 else 's'}, {p['expected']} if random, "
            f"{p['bids']} bids</title></circle>"
        )
    parts.append(
        f'<text class="axis" x="{(left + w) / 2}" y="{h - 8}" text-anchor="middle">'
        "WINS IF RANDOM (SUM OF 1/N)</text>"
        f'<text class="axis" x="16" y="{(h - pad) / 2}" text-anchor="middle" '
        f'transform="rotate(-90 16 {(h - pad) / 2})">ACTUAL WINS</text></svg>'
    )
    return "".join(parts)


def model_bars(rows: list[tuple[str, float, bool]]) -> str:
    """Typical chance each predictor gave the actual winner (higher is better)."""
    w, row, left = 560, 52, 230
    h = row * len(rows) + 50
    top = 0.3
    sx = lambda v: left + (w - left - 60) * v / top  # noqa: E731
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="mb-t">',
        '<title id="mb-t">Chance each model gave the actual winner, 2026 tenders</title>',
    ]
    for i, (label, v, is_random) in enumerate(rows):
        y = 10 + i * row
        cls = "bar-rand" if is_random else "bar-model"
        parts.append(
            f'<text class="mlab" x="{left - 12}" y="{y + 25}" text-anchor="end">{e(label)}</text>'
            f'<rect class="{cls}" x="{left}" y="{y + 6}" width="{sx(v) - left:.1f}" height="28"/>'
            f'<text class="mval{" inv" if is_random else ""}" x="{sx(v) - 10:.1f}" '
            f'y="{y + 26}" text-anchor="end">{v:.1%}</text>'
        )
    rand = next(v for _, v, r in rows if r)
    parts.append(
        f'<line class="ref" x1="{sx(rand):.1f}" x2="{sx(rand):.1f}" y1="6" y2="{h - 34}"/>'
        f'<text class="line-lab" x="{sx(rand) + 6:.1f}" y="{h - 38}">random</text>'
        f'<text class="axis" x="{(left + w) / 2}" y="{h - 8}" text-anchor="middle">'
        "CHANCE GIVEN TO THE ACTUAL WINNER</text></svg>"
    )
    return "".join(parts)


def pairs(n: int) -> str:
    return f"{n / 1000:.0f}k" if n >= 10_000 else f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def dot_bars(dots: list[tuple[str, float, int]], base_rate: float) -> str:
    """Actual bid rate of company-tender pairs, grouped by the dot the table shows."""
    rows = dots[::-1] + [("Any company", base_rate, 0)]
    w, row, left = 600, 56, 230
    h = row * len(rows) + 16
    top = max(r for _, r, _ in rows) * 1.25
    sx = lambda v: left + (w - left - 20) * v / top  # noqa: E731
    colour = {"Green dot": "var(--good)", "Amber dot": "#e0a100"}
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="db2-t">',
        '<title id="db2-t">Actual bid rate by the dot shown in the table</title>',
    ]
    for i, (label, rate, n) in enumerate(rows):
        y = 8 + i * row
        dot = colour.get(label)
        if dot:
            parts.append(f'<circle cx="{left - 168}" cy="{y + 21}" r="7" style="fill:{dot}"/>')
        parts.append(
            f'<text class="mlab" x="{left - 150 if dot else left - 168}" y="{y + 26}">{e(label)}</text>'
            f'<rect class="{"bar-rand" if dot else "bar-model"}" x="{left}" y="{y + 6}" '
            f'width="{max(sx(rate) - left, 2):.1f}" height="30"/>'
            f'<text class="mval" x="{sx(rate) + 8:.1f}" y="{y + 26}">{rate:.1%} bid</text>'
        )
        if n:
            parts.append(
                f'<text class="mval sm" x="{left - 150 if dot else left - 168}" y="{y + 44}">'
                f"{num(n)} company-tender pairs</text>"
            )
    parts.append("</svg>")
    return "".join(parts)


def chance_bars(bands: list[dict]) -> str:
    """Bidding chance predicted vs observed, by band of prediction (test half of 2026)."""
    w, h, pad, left = 560, 370, 66, 56
    top = 0.4
    band = (w - left - 10) / len(bands)
    sy = lambda v: h - pad - (h - pad - 14) * v / top  # noqa: E731
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="ch-t">',
        '<title id="ch-t">Bidding chance predicted and observed, second half of 2026</title>',
    ]
    for t in (0, 0.1, 0.2, 0.3, 0.4):
        parts.append(
            f'<line class="grid" x1="{left}" x2="{w - 10}" y1="{sy(t)}" y2="{sy(t)}"/>'
            f'<text class="tick" x="{left - 8}" y="{sy(t) + 5}" text-anchor="end">{t:.0%}</text>'
        )
    for i, d in enumerate(bands):
        x0 = left + i * band
        bw = band * 0.55
        lo, hi = d["band"]
        parts.append(
            f'<rect class="bar-obs" x="{x0 + (band - bw) / 2:.1f}" y="{sy(d["observed"]):.1f}" '
            f'width="{bw:.1f}" height="{sy(0) - sy(d["observed"]):.1f}"/>'
            f'<line class="pred" x1="{x0 + band * 0.12:.1f}" x2="{x0 + band * 0.88:.1f}" '
            f'y1="{sy(d["predicted"]):.1f}" y2="{sy(d["predicted"]):.1f}"/>'
            f'<text class="mval sm" x="{x0 + band / 2:.1f}" y="{sy(d["observed"]) - 8:.1f}" '
            f'text-anchor="middle">{d["observed"]:.0%}</text>'
            f'<text class="tick" x="{x0 + band / 2:.1f}" y="{h - pad + 20}" text-anchor="middle">'
            f"{lo:.0%}-{hi:.0%}</text>"
            f'<text class="mval sm" x="{x0 + band / 2:.1f}" y="{h - pad + 36}" text-anchor="middle">'
            f"{pairs(d['pairs'])} pairs</text>"
        )
    parts.append(
        f'<text class="axis" x="{(left + w) / 2}" y="{h - 8}" text-anchor="middle">'
        "PREDICTED CHANCE OF BIDDING</text>"
        f'<text class="axis" x="14" y="{(h - pad) / 2}" text-anchor="middle" '
        f'transform="rotate(-90 14 {(h - pad) / 2})">ACTUAL BID RATE</text></svg>'
    )
    return "".join(parts)


def calibration_bars(deciles: list[dict]) -> str:
    """Predicted vs observed mean number of bidders, by decile of prediction."""
    w, h, pad, left = 560, 360, 56, 48
    top = math.ceil(max(max(d["predicted_mean"], d["observed_mean"]) for d in deciles)) + 1
    band = (w - left - 10) / len(deciles)
    sy = lambda v: h - pad - (h - pad - 14) * v / top  # noqa: E731
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="cb-t">',
        '<title id="cb-t">Predicted and observed number of bidders by tenth, 2026</title>',
    ]
    for t in range(0, top + 1, 2):
        parts.append(
            f'<line class="grid" x1="{left}" x2="{w - 10}" y1="{sy(t)}" y2="{sy(t)}"/>'
            f'<text class="tick" x="{left - 8}" y="{sy(t) + 5}" text-anchor="end">{t}</text>'
        )
    for i, d in enumerate(deciles):
        x0 = left + i * band
        bw = band * 0.62
        parts.append(
            f'<rect class="bar-obs" x="{x0 + (band - bw) / 2:.1f}" y="{sy(d["observed_mean"]):.1f}" '
            f'width="{bw:.1f}" height="{sy(0) - sy(d["observed_mean"]):.1f}">'
            f"<title>observed {d['observed_mean']:.1f} ({d['n_notices']} tenders)</title></rect>"
            f'<line class="pred" x1="{x0 + band * 0.08:.1f}" x2="{x0 + band * 0.92:.1f}" '
            f'y1="{sy(d["predicted_mean"]):.1f}" y2="{sy(d["predicted_mean"]):.1f}">'
            f"<title>predicted {d['predicted_mean']:.1f}</title></line>"
            f'<text class="tick" x="{x0 + band / 2:.1f}" y="{h - pad + 22}" '
            f'text-anchor="middle">{i + 1}</text>'
        )
    parts.append(
        f'<text class="axis" x="{(left + w) / 2}" y="{h - 8}" text-anchor="middle">'
        "2026 TENDERS SORTED BY FORECAST, 10 GROUPS</text>"
        f'<text class="axis" x="14" y="{(h - pad) / 2}" text-anchor="middle" '
        f'transform="rotate(-90 14 {(h - pad) / 2})">AVERAGE BIDDERS</text></svg>'
    )
    return "".join(parts)


def p6_bars(bands: list[dict]) -> str:
    """Chance of 6+ bidders: forecast vs actual share, by band of forecast."""
    w, h, pad, left = 560, 370, 66, 56
    top = 0.8
    band = (w - left - 10) / len(bands)
    sy = lambda v: h - pad - (h - pad - 14) * v / top  # noqa: E731
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="p6-t">',
        '<title id="p6-t">Forecast chance of 6+ bidders against the actual share, 2026</title>',
    ]
    for t in (0, 0.2, 0.4, 0.6, 0.8):
        parts.append(
            f'<line class="grid" x1="{left}" x2="{w - 10}" y1="{sy(t)}" y2="{sy(t)}"/>'
            f'<text class="tick" x="{left - 8}" y="{sy(t) + 5}" text-anchor="end">{t:.0%}</text>'
        )
    for i, d in enumerate(bands):
        x0 = left + i * band
        bw = band * 0.55
        lo, hi = d["band"]
        label = f"{lo:.0%}+" if hi >= 1 else f"{lo:.0%}-{hi:.0%}"
        parts.append(
            f'<rect class="bar-obs" x="{x0 + (band - bw) / 2:.1f}" y="{sy(d["observed"]):.1f}" '
            f'width="{bw:.1f}" height="{sy(0) - sy(d["observed"]):.1f}"/>'
            f'<line class="pred" x1="{x0 + band * 0.12:.1f}" x2="{x0 + band * 0.88:.1f}" '
            f'y1="{sy(d["predicted"]):.1f}" y2="{sy(d["predicted"]):.1f}"/>'
            f'<text class="mval sm" x="{x0 + band / 2:.1f}" y="{sy(d["observed"]) - 8:.1f}" '
            f'text-anchor="middle">{d["observed"]:.0%}</text>'
            f'<text class="tick" x="{x0 + band / 2:.1f}" y="{h - pad + 20}" '
            f'text-anchor="middle">{label}</text>'
            f'<text class="mval sm" x="{x0 + band / 2:.1f}" y="{h - pad + 36}" '
            f'text-anchor="middle">{d["tenders"]} tenders</text>'
        )
    parts.append(
        f'<text class="axis" x="{(left + w) / 2}" y="{h - 8}" text-anchor="middle">'
        "FORECAST CHANCE OF 6+ BIDDERS</text>"
        f'<text class="axis" x="14" y="{(h - pad) / 2}" text-anchor="middle" '
        f'transform="rotate(-90 14 {(h - pad) / 2})">ACTUALLY HAD 6+</text></svg>'
    )
    return "".join(parts)


def interval_strip(tenders: list[dict]) -> str:
    """Every 2026 tender: 80% forecast range and the actual number of bidders."""
    w, h, pad, left = 560, 370, 56, 48
    rows = sorted(tenders, key=lambda t: (t["mu"], t["n"]))
    top = 16
    sx = lambda i: left + (w - left - 10) * (i + 0.5) / len(rows)  # noqa: E731
    sy = lambda v: h - pad - (h - pad - 14) * min(v, top) / top  # noqa: E731
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="is-t">',
        '<title id="is-t">80% forecast range and actual bidders, every 2026 tender</title>',
    ]
    for t in range(0, top + 1, 4):
        parts.append(
            f'<line class="grid" x1="{left}" x2="{w - 10}" y1="{sy(t)}" y2="{sy(t)}"/>'
            f'<text class="tick" x="{left - 8}" y="{sy(t) + 5}" text-anchor="end">{t}</text>'
        )
    for i, t in enumerate(rows):
        parts.append(
            f'<line class="range" x1="{sx(i):.1f}" x2="{sx(i):.1f}" y1="{sy(t["lo"]):.1f}" '
            f'y2="{sy(t["hi"]):.1f}"/>'
        )
    for i, t in enumerate(rows):
        cls = "in" if t["lo"] <= t["n"] <= t["hi"] else "out"
        parts.append(f'<circle class="act {cls}" cx="{sx(i):.1f}" cy="{sy(t["n"]):.1f}" r="1.6"/>')
    parts.append(
        f'<text class="axis" x="{(left + w) / 2}" y="{h - 8}" text-anchor="middle">'
        f"{len(rows):,} TENDERS, FROM FEWEST TO MOST FORECAST BIDDERS</text>"
        f'<text class="axis" x="14" y="{(h - pad) / 2}" text-anchor="middle" '
        f'transform="rotate(-90 14 {(h - pad) / 2})">BIDDERS</text></svg>'
    )
    return "".join(parts)


def bidders_grid(counts: list[list[int]], cap: int) -> str:
    """Forecast (rounded) vs actual bidders: share of each forecast row, as a heatmap."""
    # Forecasts of 8+ are rare: pool them into one row so a handful of tenders
    # does not look like a pattern.
    pool = 8
    merged = {r: counts[r] for r in range(1, pool) if sum(counts[r])}
    merged[pool] = [sum(counts[r][c] for r in range(pool, cap + 1)) for c in range(cap + 1)]
    rows = list(merged)
    cols = list(range(1, cap + 1))
    cell, left, topm = 36, 70, 30
    w = left + cell * len(cols) + 10
    h = topm + cell * len(rows) + 60
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="bg-t">',
        '<title id="bg-t">Forecast against actual number of bidders, 2026 tenders</title>',
    ]
    for j, c in enumerate(cols):
        label = f"{c}+" if c == cap else str(c)
        parts.append(
            f'<text class="tick" x="{left + j * cell + cell / 2}" y="{topm - 8}" '
            f'text-anchor="middle">{label}</text>'
        )
    for i, r in enumerate(rows):
        total = sum(merged[r])
        y = topm + i * cell
        parts.append(
            f'<text class="tick" x="{left - 10}" y="{y + cell / 2 + 5}" text-anchor="end">'
            f"{f'{r}+' if r == pool else r}</text>"
        )
        for j, c in enumerate(cols):
            k = merged[r][c]
            share = k / total
            x = left + j * cell
            diag = " diag" if c == r and r < pool else ""
            parts.append(
                f'<rect class="cellh{diag}" x="{x + 1}" y="{y + 1}" width="{cell - 2}" '
                f'height="{cell - 2}" style="fill-opacity:{min(0.08 + share * 2.2, 1):.2f}"/>'
            )
            if k:
                cls = "inv" if 0.08 + share * 2.2 > 0.5 else ""
                parts.append(
                    f'<text class="mval sm {cls}" x="{x + cell / 2}" y="{y + cell / 2 + 4}" '
                    f'text-anchor="middle">{k}</text>'
                )
    parts.append(
        f'<text class="axis" x="{left + cell * len(cols) / 2}" y="{h - 14}" '
        'text-anchor="middle">ACTUAL BIDDERS</text>'
        f'<text class="axis" x="14" y="{topm + cell * len(rows) / 2}" text-anchor="middle" '
        f'transform="rotate(-90 14 {topm + cell * len(rows) / 2})">FORECAST</text></svg>'
    )
    return "".join(parts)


def err_hist(T: list[dict]) -> tuple[str, float, float]:
    """Actual minus forecast bidders, every 2026 tender."""
    errs = [t["n"] - round(t["mu"]) for t in T]
    ks = list(range(-5, 6))
    cnt = {k: 0 for k in ks}
    for x in errs:
        cnt[max(-5, min(5, x))] += 1
    w, h, pad, left = 560, 340, 70, 30
    top = max(cnt.values()) * 1.12
    band = (w - left - 10) / len(ks)
    sy = lambda c: h - pad - (h - pad - 30) * c / top  # noqa: E731
    p = [f'<svg viewBox="0 0 {w} {h}">']
    for i, k in enumerate(ks):
        x = left + i * band
        c = cnt[k]
        cls = "bar-rand" if abs(k) <= 2 else "bar-model"
        lab = "&le;-5" if k == -5 else "5+" if k == 5 else f"{k:+d}" if k else "exact"
        p.append(
            f'<rect class="{cls}" x="{x + 3:.1f}" y="{sy(c):.1f}" width="{band - 6:.1f}" height="{sy(0) - sy(c):.1f}"/>'
            f'<text class="mval sm" x="{x + band / 2:.1f}" y="{sy(c) - 6:.1f}" text-anchor="middle">{c / len(T):.0%}</text>'
            f'<text class="tick" x="{x + band / 2:.1f}" y="{h - pad + 20}" text-anchor="middle">{lab}</text>'
        )
    # Bracket over the highlighted bars (off by two at most) with their share.
    near = sum(cnt[k] for k in ks if abs(k) <= 2) / len(T)
    bx0, bx1 = left + 3 * band + 3, left + 8 * band - 3
    by = sy(max(cnt[k] for k in ks if abs(k) <= 2)) - 26
    p.append(
        f'<path class="brace" d="M{bx0:.1f},{by + 8:.1f} V{by:.1f} H{bx1:.1f} V{by + 8:.1f}"/>'
        f'<text class="mval" x="{(bx0 + bx1) / 2:.1f}" y="{by - 8:.1f}" text-anchor="middle">'
        f"{near:.0%} within &plusmn;2</text>"
    )
    p.append(
        f'<text class="mval sm" x="{left + band * 0.5}" y="{h - pad + 38}">fewer than forecast</text>'
        f'<text class="mval sm" x="{w - 10 - band * 0.5}" y="{h - pad + 38}" text-anchor="end">more than forecast</text>'
        f'<text class="axis" x="{(w + left) / 2}" y="{h - 8}" text-anchor="middle">ACTUAL BIDDERS MINUS FORECAST</text></svg>'
    )
    w1 = sum(1 for x in errs if abs(x) <= 1) / len(errs)
    w2 = sum(1 for x in errs if abs(x) <= 2) / len(errs)
    return "".join(p), w1, w2


def dumbbell(T: list[dict], every: int = 5) -> str:
    """Every `every`-th tender, sorted by forecast: range as a band, forecast as a line,
    actual as dots (red when outside the range)."""
    rows = sorted(T, key=lambda t: (t["mu"], t["n"]))
    pick = rows[every // 2 :: every]
    k = len(pick)
    w, row, left, top_pad = 560, 3.0, 56, 10
    h = top_pad + row * k + 60
    top = 16
    sx = lambda v: left + (w - left - 20) * min(v, top) / top  # noqa: E731
    ys = [top_pad + i * row + row / 2 for i in range(k)]
    p = [
        f'<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-labelledby="db-t">',
        f'<title id="db-t">Every {every}th tender of 2026: forecast range and actual bidders</title>',
    ]
    for t in range(0, top + 1, 2):
        p.append(
            f'<line class="grid" x1="{sx(t)}" x2="{sx(t)}" y1="{top_pad}" y2="{top_pad + row * k}"/>'
            f'<text class="tick" x="{sx(t)}" y="{top_pad + row * k + 22}" text-anchor="middle">{t}</text>'
        )
    edge_lo = " ".join(f"{sx(t['lo']):.1f},{y:.1f}" for t, y in zip(pick, ys, strict=True))
    edge_hi = " ".join(
        f"{sx(t['hi']):.1f},{y:.1f}" for t, y in zip(reversed(pick), reversed(ys), strict=True)
    )
    line = " ".join(f"{sx(t['mu']):.1f},{y:.1f}" for t, y in zip(pick, ys, strict=True))
    p.append(
        f'<polygon class="band80" points="{edge_lo} {edge_hi}"/>'
        f'<polyline class="fcline" points="{line}"/>'
    )
    for t, y in zip(pick, ys, strict=True):
        inside = t["lo"] <= t["n"] <= t["hi"]
        p.append(
            f'<circle class="act {"in" if inside else "out"}" cx="{sx(t["n"]):.1f}" cy="{y:.1f}" r="2.3"/>'
        )
    mid = top_pad + row * k / 2
    p.append(
        f'<text class="axis" x="{(w + left) / 2}" y="{h - 8:.0f}" text-anchor="middle">NUMBER OF BIDDERS</text>'
        f'<text class="axis" x="16" y="{mid:.0f}" text-anchor="middle" transform="rotate(-90 16 {mid:.0f})">'
        f"{k} TENDERS, FEWEST TO MOST FORECAST</text></svg>"
    )
    return "".join(p)


def flagged(T: list[dict]) -> str:
    """Tenders forecast quiet vs crowded: share that actually had 6+ bidders."""
    groups = [
        ("Forecast: up to 5 bidders", [t for t in T if t["mu"] < 5.5]),
        ("Forecast: 6+ bidders", [t for t in T if t["mu"] >= 5.5]),
    ]
    w = 560
    h = 200
    p = [f'<svg viewBox="0 0 {w} {h}">']
    for i, (lab, g) in enumerate(groups):
        y = 20 + i * 90
        crowded = sum(1 for t in g if t["n"] >= 6) / len(g)
        x0 = 10
        ww = w - 20
        p.append(
            f'<text class="mlab" x="{x0}" y="{y}">{lab} ({len(g)} tenders)</text>'
            f'<rect class="bar-model" x="{x0}" y="{y + 10}" width="{ww * (1 - crowded):.1f}" height="40"/>'
            f'<rect class="bar-long" x="{x0 + ww * (1 - crowded):.1f}" y="{y + 10}" width="{ww * crowded:.1f}" height="40"/>'
            f'<text class="mval" x="{x0 + 10}" y="{y + 36}">{1 - crowded:.0%} had up to 5</text>'
            f'<text class="mval" x="{x0 + ww - 10}" y="{y + 36}" text-anchor="end">{crowded:.0%} had 6+</text>'
        )
    p.append("</svg>")
    return "".join(p)


def bid_value_bars(c: float, m: float, n_max: int = 12) -> str:
    """Expected value of one bid, as a share of contract value: M/n - c, by bidders n."""
    w, h, pad, left = 560, 360, 70, 84
    ns = list(range(2, n_max + 1))
    vals = [m / n - c for n in ns]
    y_hi, y_lo = max(vals) * 1.25, min(vals) * 1.6
    band = (w - left - 10) / len(ns)
    sy = lambda v: 24 + (h - pad - 24) * (y_hi - v) / (y_hi - y_lo)  # noqa: E731
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="bv-t">',
        '<title id="bv-t">Expected value of one bid by number of bidders</title>',
    ]
    for t in (0.01, 0.005, 0.0, -0.005):
        if y_lo <= t <= y_hi:
            parts.append(
                f'<line class="grid" x1="{left}" x2="{w - 10}" y1="{sy(t):.1f}" y2="{sy(t):.1f}"/>'
                f'<text class="tick" x="{left - 8}" y="{sy(t) + 5:.1f}" text-anchor="end">'
                f"{t * 100:+.1f}%</text>".replace("+0.0%", "0%")
            )
    for i, (n, v) in enumerate(zip(ns, vals, strict=True)):
        x = left + i * band
        y0, y1 = sorted((sy(0), sy(v)))
        cls = "gain" if v >= 0 else "loss"
        parts.append(
            f'<rect class="{cls}" x="{x + 4:.1f}" y="{y0:.1f}" width="{band - 8:.1f}" '
            f'height="{max(y1 - y0, 1):.1f}"/>'
            f'<text class="tick" x="{x + band / 2:.1f}" y="{h - pad + 22}" '
            f'text-anchor="middle">{n}</text>'
        )
    parts.append(
        f'<line class="axis0" x1="{left}" x2="{w - 10}" y1="{sy(0):.1f}" y2="{sy(0):.1f}"/>'
        f'<text class="zone-lab" x="{left + 8}" y="{sy(y_hi * 0.9):.1f}">BID PAYS</text>'
        f'<text class="zone-lab" x="{w - 14}" y="{sy(y_lo * 0.9):.1f}" text-anchor="end">'
        "BID LOSES MONEY</text>"
        f'<text class="axis" x="{(left + w) / 2}" y="{h - 14}" text-anchor="middle">'
        "NUMBER OF BIDDERS</text>"
        f'<text class="axis" x="16" y="{(h - pad) / 2}" text-anchor="middle" '
        f'transform="rotate(-90 16 {(h - pad) / 2})">EXPECTED VALUE OF A BID</text></svg>'
    )
    return "".join(parts)


def country_bars(rows: list[tuple[str, float, float]]) -> str:
    """Share of bids on crowded tenders, by country, with what the losing bids cost."""
    w, row, left = 560, 46, 150
    h = row * len(rows) + 10
    sx = lambda v: left + (w - left - 120) * v  # noqa: E731
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="cb2-t">',
        '<title id="cb2-t">Share of bids on crowded tenders by country, and cost of the losing bids</title>',
    ]
    for i, (name, share, eur) in enumerate(rows):
        y = 6 + i * row
        parts.append(
            f'<text class="mlab" x="{left - 12}" y="{y + 22}" text-anchor="end">{e(name)}</text>'
            f'<rect class="loss" x="{left}" y="{y + 4}" width="{sx(share) - left:.1f}" height="26"/>'
            f'<text class="mval" x="{sx(share) + 8:.1f}" y="{y + 22}">{share:.0%}'
            f'<tspan class="sub"> · &euro;{eur / 1e6:,.0f}M</tspan></text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def signed(t: int) -> str:
    return f"{t:+d}" if t else "0"


def funnel(f: dict, market: dict) -> str:
    """From every bidding company to the strong leads. Widths are a funnel shape, not to scale."""
    hot, warm = f["classes"].get("hot", 0), f["classes"].get("warm", 0)
    steps = [
        (f["firms"], f"companies bid on {num(market['tenders'])} tenders"),
        (f["min_bids"], "with 5 or more bids (a national group is one account)"),
        (f["active"], "still active (not bankrupt)"),
        (f["sized"], "mid-sized and large contractors (typical tender 50 MSEK+)"),
        (f["leads"], "a pain point in their bids that a Brickanta feature solves"),
        (hot + warm, "strong leads"),
    ]
    rows = "".join(
        f'<div class="step s{i}"><div class="cone"><i style="width:{100 - 15 * i}%">'
        f"{num(n)}</i></div><span>{label}</span></div>"
        for i, (n, label) in enumerate(steps)
    )
    return f'<div class="funnel">{rows}</div>'


def frac(a: str, b: str) -> str:
    return f"<mfrac><mrow>{a}</mrow><mrow>{b}</mrow></mfrac>"


def math_(body: str) -> str:
    return f'<math display="block" class="eq">{body}</math>'


def part(n: int, title: str, anchor: str) -> str:
    """Opening band of one of the page's four parts."""
    return (
        f'<header class="part" id="{anchor}"><p class="kicker">Part {n} of 4</p>'
        f"<h1>{title}</h1></header>"
    )


def steps(*cards: tuple[str, str], numbered: bool = True) -> str:
    """One card per work step, numbered and joined by connectors."""
    parts = []
    for i, (head, body) in enumerate(cards, 1):
        num_badge = f'<span class="no">{i}</span>' if numbered else ""
        parts.append(
            f'<div class="stp">{num_badge}<h4>{head}</h4><div class="body">{body}</div></div>'
        )
    return f'<div class="steps" style="--n:{len(cards)}">{"".join(parts)}</div>'


def record_html(a: dict) -> str:
    """Full record of one lead, shown in a row under it when the row is clicked."""
    bars = "".join(
        f'<div class="band"><span class="k">{e(k)}</span><div class="track">'
        f'<i class="wins" style="width:{b["wins"] / b["bids"]:.1%}">'
        f"<em>{b['wins'] or ''}</em></i>"
        f'<i class="exp" style="left:{min(b["expected"] / b["bids"], 1):.1%}">'
        f"<em>{b['expected']:.1f}</em></i>"
        f'<span class="n">{b["bids"]}</span></div></div>'
        for k, b in a["bands"].items()
        if b["bids"]
    )
    work = "".join(
        f"<li>{e(w['work'])}<span>{w['wins']}/{w['bids']} won</span></li>" for w in a["work"]
    )
    beaten = "".join(
        f"<li>{co(c['name'])}<span>{c['times']}&times;</span></li>" for c in a["beaten_by"]
    )

    def day(iso: str | None) -> str:
        return f"{short_date(iso)} '{iso[2:4]}" if iso else ""

    recent = "".join(
        f'<li class="t"><b class="wl {"good" if r["won"] else "bad"}">{"W" if r["won"] else "L"}</b>'
        f'<a href="{e(r["url"])}">{e(r["buyer"])}</a>'
        f"<span>{r['bidders']} bids{lots_note(r.get('lots', 1))}, {e(day(r['date']))}</span></li>"
        for r in a["recent"]
    )
    return f"""<tr class="rec" id="rec-{e(a["slug"])}"><td colspan="4"><div class="rec-box">
<div class="rec-grid">
<section><h4>By number of bidders</h4>
<p class="rec-key"><i class="sw bids"></i>bids <i class="sw wins"></i>won
<i class="sw exp"></i>expected if random</p>{bars}</section>
<section><h4>Work type</h4><ul>{work}</ul></section>
<section><h4>Lost most often to</h4><ul>{beaten}</ul></section>
<section><h4>Latest tenders</h4><ul>{recent}</ul></section>
</div></div></td></tr>"""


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


def lots_note(k: int) -> str:
    return f" · {k} lots" if k > 1 else ""


def ref_counts(funnel: dict) -> str:
    n = funnel.get("references", {})
    m = n.get("case_study", {})
    return (
        f"case study of {m.get('head_to_head', 0)} a direct competitor · "
        f"{m.get('same_buyer', 0)} the same buyer · "
        f"{m.get('same_work', 0)} the same type of work · {m.get('none', 0)} none · "
        f"{n.get('intro', 0)} with an intro"
    )


def ref_tag(c: dict) -> str:
    tags = ["Case study"] if c.get("case_study") else []
    tags += ["Warm intro"] if c.get("intros") else []
    return "".join(f'<span class="ref-tag">{e(t)}</span>' for t in tags)


def ref_block(c: dict) -> str:
    """The customer story to send, who can introduce, and the opening line."""
    m, intro = c.get("case_study"), c.get("intros", [])
    if not m and not intro:
        return ""
    out = '<div class="ang ref">'
    if m:
        fact = e(m["fact"])
        if m["url"] != m["story"]:  # the TED notice behind a direct competitor
            fact = f'<a href="{e(m["url"])}">{fact}</a>'
        out += (
            f'<b class="angle-title">Case study: <a href="{e(m["story"])}">{e(m["customer"])}</a>'
            f'</b><span class="fact">{fact}</span>'
        )
    if c.get("opener"):
        out += f'<span class="opener">Opening line: “{e(c["opener"])}”</span>'
    for w in intro:
        out += (
            f'<b class="angle-title intro">Intro via: <a href="{e(w["url"])}">{e(w["via"])}</a>'
            f' <span class="role">({e(w["role"])})</span></b><span class="fact">{e(w["why"])}</span>'
        )
    return out + "</div>"


def direct_refs(leads: list[dict]) -> str:
    """Every lead on the list with an intro or a customer among its direct competitors."""

    def strength(c: dict) -> int:
        if c.get("intros"):
            return 0
        return 1 if c.get("case_study") and c["case_study"]["rule"] == "head_to_head" else 2

    rows = sorted((c for c in leads if strength(c) < 2), key=strength)
    if not rows:
        return ""
    body = "".join(
        f'<tr class="row {c["class"]}"><td class="lead">{e(c["name"])}'
        f'<span class="badge {c["class"]}">{CLASS_LABEL[c["class"]]}</span>{ref_tag(c)}</td>'
        f'<td data-label="Case study and intro" class="angle">{ref_block(c)}</td></tr>'
        for c in rows
    )
    return (
        '<h3 id="references">Introductions and direct competitors</h3>'
        '<p class="keynote">Every lead on the full list that someone close to Brickanta can'
        " introduce, or that bid against a Brickanta customer.</p>"
        '<table class="leads refs"><colgroup><col class="c-lead"><col></colgroup>'
        "<thead><tr><th>Lead</th><th>Case study, intro and opening line</th></tr></thead>"
        f"<tbody>{body}</tbody></table>"
    )


def lead_name(c: dict) -> str:
    return f'<a class="toggle" href="#rec-{e(c["record"]["slug"])}">{e(c["name"])}</a>'


def lead_table(rows: list[dict], m: dict) -> str:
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
            won = f'<li>Won <a href="{e(w["url"])}">a contract</a> (announced {e(w["date_text"])})</li>'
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
        angle += ref_block(c)
        body.append(
            f'<tr class="row {c["class"]}">'
            f'<td class="lead">{lead_name(c)}'
            f'<span class="badge {c["class"]}">{CLASS_LABEL[c["class"]]}</span>'
            f"{ref_tag(c)}</td>"
            f'<td data-label="Why they are a lead"><ul>{"".join(why)}</ul></td>'
            f'<td data-label="Why now">{now}</td>'
            f'<td data-label="Angle" class="angle">{angle}</td></tr>' + record_html(c["record"])
        )
    return (
        '<table class="leads"><colgroup><col class="c-lead"><col class="c-why">'
        '<col class="c-now"><col class="c-say"></colgroup><thead><tr><th>Lead</th>'
        "<th>Why they are a lead</th><th>Why now</th><th>Angle</th></tr></thead>"
        f"<tbody>{''.join(body)}</tbody></table>"
    )


STYLE = """
:root{--bg:#fffaf0;--paper:#fffefa;--fg:#262626;--muted:#616161;--quiet:#9b9691;
--line:#d7d2c8;--navy:#0a142d;--red:#ff1e00;--blue:#0099ff;--cream:#f5f0e6;
--card:#fffefa;--brand:#0a142d;--accent:#0099ff;--accent2:#ff1e00;--good:#0a7a4f;
--grid:#e6e1d7;--warm:#ff1e00;--quote:#f5f0e6;
--barbid:#dfe3ec;--barwin:#9fd3f5;--f0:#e3e7f0;--f1:#c9d0e0;--f2:#aab4cc;--f3:#6c7a9c;
--f4:#3a4768;--f5:#0a142d}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0a142d;--paper:#0e1a38;
--fg:#f5f0e6;--muted:#c8c3b9;--quiet:#9b9691;--line:#26345a;--cream:#14204a;--card:#0e1a38;
--brand:#f5f0e6;--accent:#4db8ff;--grid:#1d2a52;--quote:#14204a;--navy:#f5f0e6;--good:#5fd3a0;
--barbid:#26345a;--barwin:#1f6a9e;--f0:#26345a;--f1:#34456f;--f2:#4a5d8a;--f3:#9aa8c7;
--f4:#c8d0e2;--f5:#f5f0e6}}
:root[data-theme="dark"]{--bg:#0a142d;--paper:#0e1a38;--fg:#f5f0e6;--muted:#c8c3b9;
--quiet:#9b9691;--line:#26345a;--cream:#14204a;--card:#0e1a38;--brand:#f5f0e6;--accent:#4db8ff;
--grid:#1d2a52;--quote:#14204a;--navy:#f5f0e6;--good:#5fd3a0;
--barbid:#26345a;--barwin:#1f6a9e;--f0:#26345a;--f1:#34456f;--f2:#4a5d8a;--f3:#9aa8c7;
--f4:#c8d0e2;--f5:#f5f0e6}
*{box-sizing:border-box}
html{font-size:22.5px}
body{margin:0;background:var(--bg);color:var(--fg);
font:1rem/1.5 Geist,system-ui,-apple-system,"Segoe UI",sans-serif}
h1,h2,h3,h4,.bar,.badge,th,.legend{font-family:Tektur,Geist,system-ui,sans-serif}
a{color:var(--fg);text-decoration-color:var(--red);text-underline-offset:3px}
.frame{width:min(94vw,1800px);margin:0 auto;border-left:1px solid var(--line);
border-right:1px solid var(--line)}
.bar{display:flex;align-items:center;gap:9px;padding:13px 22px;border-bottom:1px solid var(--line);
font-size:1.2rem}
.bar .mark{width:16px;height:16px;background:var(--red);transform:skewY(-20deg)}
.bar .week{margin-left:auto;color:var(--fg);font-weight:500;text-align:right}
.title{padding:36px 22px 25px;border-bottom:1px solid var(--line)}
.kicker{font-family:Tektur,Geist,sans-serif;font-size:.8rem;font-weight:500;letter-spacing:.08em;
text-transform:uppercase;color:var(--red);margin:0 0 9px}
.title p.kicker{font-size:.8rem;color:var(--red);margin:0 0 9px}
.part{margin:0 -22px;padding:58px 22px 29px;border-top:3px solid var(--navy);background:var(--cream)}
.part h1{font-size:clamp(1.9rem,4.5vw,2.9rem);line-height:1.05;margin:0 0 11px;font-weight:600;
letter-spacing:-.01em}
.part p{margin:0;max-width:810px;font-size:1.08rem;color:var(--muted)}
.part p.kicker{font-size:.8rem;color:var(--red);margin:0 0 9px}
.part + h2{border-top:0}
.frame > .part{margin:0}.frame > .part + .title{padding-top:25px}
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
table.leads .c-lead{width:14%}table.leads .c-why{width:25%}table.leads .c-now{width:21%}
table.leads .c-say{width:40%}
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
.ref-tag{display:block;width:fit-content;margin:6px 0 0 1px;font-family:Geist,system-ui,sans-serif;
font-size:.72rem;font-weight:500;color:var(--accent);border:1px solid var(--accent);border-radius:3px;
padding:1px 6px;text-transform:uppercase;letter-spacing:.06em}
.ref .role{font-weight:400;color:var(--muted)}
.ang.ref{border-top:1px dashed var(--line);padding-top:10px}
.ref .opener{display:block;margin-top:5px;font-style:italic;color:var(--fg)}
.ref .angle-title.intro{margin-top:9px}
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
h2{margin:0 -16px 9px;padding:22px 14px 0}.part{margin:0 -14px;padding:43px 14px 22px}}

table.leads tr.row{cursor:pointer}
table.leads tr.row:hover td{background:var(--paper)}
table.leads tr.row.open td{border-bottom-color:transparent;background:var(--paper)}
.more{display:block;margin-top:9px;font-family:Geist,system-ui,sans-serif;font-weight:400;
font-size:.72rem;color:var(--quiet)}
.more::before{content:"+ "}tr.row.open .more::before{content:"- "}
tr.rec{display:none}tr.rec.open{display:table-row}html:not(.js) tr.rec:target{display:table-row}
tr.rec>td{padding:0 9px 18px;background:var(--paper)}
.rec-box{border-top:1px dashed var(--line);padding-top:13px}
.rec-head{margin:0 0 13px;font-size:.95rem}.rec-head span{color:var(--muted)}
.rec-grid{display:grid;grid-template-columns:1.5fr 1fr 1fr 1.2fr;gap:24px}
.rec-grid h4{margin:0 0 7px;font-size:.78rem;font-weight:500;color:var(--muted);
text-transform:uppercase;letter-spacing:.05em}
table.leads .rec-grid ul{list-style:none;padding:0;margin:0;font-size:.85rem}
.rec-grid li{display:flex;justify-content:space-between;gap:9px;padding:5px 0;
border-bottom:1px solid var(--grid)}
.rec-grid li span{color:var(--muted);font-size:.78rem;white-space:nowrap;text-align:right}
.band{display:grid;grid-template-columns:2.6em 1fr;gap:9px;align-items:center;margin:0 0 22px}
.band .k{font-family:Tektur,sans-serif;font-size:.8rem;color:var(--muted)}
.band .track{position:relative;height:26px;background:var(--barbid)}
.band i{position:absolute;left:0;top:0;height:100%;font-style:normal}
.band em,.band .n{font-style:normal;font-size:.85rem;font-weight:700;line-height:26px;color:var(--fg)}
.band i.wins{background:var(--barwin)}.band i.wins em{position:absolute;right:7px}
.band i.exp{width:2px;margin-left:-1px;background:var(--fg);top:-3px;height:32px}
.band i.exp em{position:absolute;top:30px;left:50%;transform:translateX(-50%);font-size:.75rem;
line-height:1.2}
.band .n{position:absolute;right:8px;top:0}
.rec-key{font-size:.72rem;color:var(--muted);margin:0 0 11px}
.rec-key .sw{display:inline-block;width:.9em;height:.7em;margin:0 4px 0 9px;vertical-align:-.05em}
.rec-key .sw:first-child{margin-left:0}.sw.bids{background:var(--barbid)}
.sw.wins{background:var(--barwin)}.sw.exp{width:2px;background:var(--fg)}
.rec-grid li.t{justify-content:flex-start;align-items:baseline}
.rec-grid li.t a{flex:1}
.wl{font-family:Tektur,sans-serif;width:1.1em}
.funnel{margin:18px 0 9px;max-width:1300px}
.step{display:grid;grid-template-columns:minmax(0,1.1fr) 1fr;gap:18px;align-items:center;
margin:0 0 4px}
.step .cone{display:flex;justify-content:center}
.step .cone i{display:block;height:44px;line-height:44px;text-align:center;font-style:normal;
font-family:Tektur,sans-serif;font-size:1.15rem;font-weight:600}
.s0 .cone i{background:var(--f0)}.s1 .cone i{background:var(--f1)}.s2 .cone i{background:var(--f2)}
.s3 .cone i{background:var(--f3);color:var(--bg)}.s4 .cone i{background:var(--f4);color:var(--bg)}
.s5 .cone i{background:var(--f5);color:var(--bg)}
.step span{font-size:.95rem}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:22px;margin:9px 0}
.pair figure{margin:0}.pair svg{max-width:none;margin:0}
figcaption{font-size:.85rem;color:var(--muted);margin-top:4px}
svg.wide{max-width:1100px}
.legend i{display:inline-block;width:.8em;height:.8em;margin-right:5px;vertical-align:-.05em}
figure.solo{margin:14px auto;max-width:1100px}figure.solo figcaption{text-align:center}
svg .note-svg{fill:var(--muted);font-size:12px}
.flow{display:grid;gap:11px;align-items:stretch;
margin:16px 0 7px}
svg .slope{stroke-width:3}svg .slope.up,svg .end.up{stroke:var(--accent);fill:var(--accent)}
svg .slope.down,svg .end.down{stroke:var(--muted);fill:var(--muted)}
svg .lab{font-size:15px}svg .lab.up{fill:var(--accent)}svg .lab.down{fill:var(--muted)}
p.say{font-size:1.1rem;font-weight:500;margin:4px 0 11px}
.flow .card{background:var(--paper);border:1px solid var(--line);padding:13px 14px}
.flow .card b{display:block;font-family:Tektur,sans-serif;font-size:1.15rem;margin-bottom:4px}
.flow .card span{font-size:.88rem;color:var(--muted);display:block}
.flow .card span b{display:inline;font-family:Geist,sans-serif;font-size:.88rem;color:var(--fg)}
.flow .card ul{margin:4px 0 0;padding-left:1.1em;font-size:.85rem;color:var(--muted)}
.flow .card ul b{display:inline;font-family:Geist,sans-serif;font-size:.85rem;color:var(--fg)}
.fig-title{font-family:Tektur,sans-serif;font-size:1.05rem;font-weight:600;margin:0 0 4px;
text-align:center}
.key-in{justify-content:center}
.steps{display:grid;grid-template-columns:repeat(var(--n),1fr);gap:22px;margin:26px 0 18px;
position:relative}
.steps::before{content:"";position:absolute;left:6%;right:6%;top:0;border-top:2px solid var(--f2)}
.stp{position:relative;background:var(--paper);border:1px solid var(--line);
border-top:3px solid var(--navy);padding:26px 16px 14px}
.stp .no{position:absolute;top:-15px;left:50%;transform:translateX(-50%);width:28px;height:28px;
border-radius:50%;background:var(--navy);color:var(--bg);font-family:Tektur,sans-serif;
font-weight:600;font-size:.85rem;line-height:28px;text-align:center}
.stp h4{font-family:Tektur,sans-serif;font-size:1rem;font-weight:600;text-align:center;
margin:0 0 9px;text-transform:none;letter-spacing:0;color:var(--fg)}
.stp .body{font-size:.86rem;color:var(--muted);line-height:1.45}
.stp .body b{color:var(--fg);font-weight:600}
.stp ul{margin:0;padding-left:1.05em}.stp li{margin:0 0 3px}
.stp .big{display:block;text-align:center;font-family:Geist,sans-serif;font-weight:600;font-size:1.15rem;
color:var(--fg);margin:6px 0}
.rule .stp{border-top-color:var(--f2)}
math.eq{font-size:1.35rem;margin:8px 0 10px;color:var(--fg)}
.side{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:36px;align-items:start;
margin:14px 0}
.side figure{margin:0}.side svg{max-width:none;margin:6px 0 0}.col{display:grid;gap:56px}
.movers{list-style:none;padding:0;margin:0 auto;max-width:420px}
.movers li{display:flex;justify-content:space-between;gap:12px;padding:9px 0;
border-bottom:1px solid var(--line);font-size:.92rem}
.movers b{font-family:Geist,sans-serif;font-weight:600}
.also{font-size:.9rem;color:var(--muted);margin:4px 0 0}
@media (max-width:900px){.side{grid-template-columns:1fr}}
@media (max-width:900px){.steps{grid-template-columns:1fr}.steps::before{display:none}}
svg .axis{font-family:Tektur,sans-serif;font-size:14px;letter-spacing:.06em;fill:var(--muted)}
svg .tick{font-size:14px}
svg .zone.up{fill:var(--accent);fill-opacity:.07}svg .zone.down{fill:var(--navy);fill-opacity:.04}
svg .zone-lab{font-family:Tektur,sans-serif;font-size:13px;letter-spacing:.06em;fill:var(--muted)}
svg .line-lab{font-size:13px;fill:var(--muted);font-style:italic}
svg .dot{fill:var(--navy);fill-opacity:.75}
svg .bar-model{fill:var(--f2)}svg .bar-rand{fill:var(--navy)}svg .bar-long{fill:var(--barwin)}
svg .bar-obs{fill:var(--f2)}svg .pred{stroke:var(--navy);stroke-width:3}
svg .mlab{font-size:15px;fill:var(--fg)}svg .mval{font-size:14px;font-weight:600;fill:var(--fg)}
svg .mval.inv,svg .mval.sm.inv{fill:var(--bg)}
svg .range{stroke:var(--f1);stroke-width:1.2}svg .act.in{fill:var(--navy)}
svg .act.out{fill:var(--red)}svg .band80{fill:var(--f1);fill-opacity:.7}svg .gain{fill:var(--f2)}svg .loss{fill:var(--red);fill-opacity:.75}svg .axis0{stroke:var(--fg);stroke-width:1.5}svg .mval .sub{font-weight:400;fill:var(--muted)}svg .brace{fill:none;stroke:var(--navy);stroke-width:1.5}svg .fcline{fill:none;stroke:var(--navy);stroke-width:2}svg .rangebar{stroke:var(--f1);stroke-width:4;stroke-linecap:round}svg .fc{stroke:var(--navy);stroke-width:2}svg .cellh{fill:var(--navy)}
svg .cellh.diag{stroke:var(--red);stroke-width:1.5}svg .mval.sm{font-size:12px;font-weight:500;fill:var(--muted)}
.key-in{display:flex;gap:16px;font-size:.8rem;color:var(--muted);margin:0 0 2px}
.key-in i{display:inline-block;width:1em;height:.75em;margin-right:5px;vertical-align:-.05em}
.flow .arrow{align-self:center;font-size:1.4rem;color:var(--quiet)}
.chips{display:flex;flex-wrap:wrap;gap:7px;margin:9px 0;padding:0;list-style:none}
.chips.center{justify-content:center}.chips li{border:1px solid var(--line);padding:3px 10px;font-size:.85rem;background:var(--paper)}
.small{font-size:.8rem;color:var(--muted)}
@media (max-width:1100px){.rec-grid{grid-template-columns:1fr 1fr}}
@media (max-width:900px){.pair{grid-template-columns:1fr}
.flow{grid-template-columns:1fr!important}.flow .arrow{transform:rotate(90deg);justify-self:center}}
@media (max-width:648px){table.leads tr.rec{display:none}table.leads tr.rec.open{display:block}
tr.rec>td{padding:0 0 13px}.rec-grid{grid-template-columns:1fr}}
"""


def main() -> None:
    val = load(MODEL / "validation.json")
    crowd = load(MODEL / "crowding.json")
    acc = load(OUTPUT / "accounts.json")
    signal = load(OUTPUT / "weekly_signal.json")
    calls = load(OUTPUT / "call_list.json")
    try:
        co = load(OUTPUT / "change_orders.json")
    except FileNotFoundError:
        co = {}
    tc_path = OUTPUT / "corrections.json"  # load() exits on a missing file
    tc = load(tc_path) if tc_path.exists() else {}

    market = acc["market"]
    base = acc["scenarios"]["base"]
    names = {
        "DEU": "Germany",
        "FRA": "France",
        "ESP": "Spain",
        "SWE": "Sweden",
        "NLD": "the Netherlands",
        "POL": "Poland",
        "BEL": "Belgium",
    }
    ec = load(MODEL / "europe_cost.json")
    eu_loss = {
        k: sum(v["lost_bid_cost_eur"][k] for v in ec["countries"].values())
        for k in ("optimistic", "base", "conservative")
    }
    shares = {c: v["share_bids_long_shot"] for c, v in ec["countries"].items()}
    swe_share = shares["SWE"]
    top = sorted((c for c in shares if c != "SWE"), key=lambda c: -shares[c])[:3]
    top_countries = ", ".join(names[c] for c in top[:-1]) + " and " + names[top[-1]]
    top_share_lo, top_share_hi = min(shares[c] for c in top), max(shares[c] for c in top)
    eu_long_share = sum(v["long_shot_bids"] for v in ec["countries"].values()) / sum(
        v["bids"] for v in ec["countries"].values()
    )
    country_rows = sorted(
        (
            (names[c], v["share_bids_long_shot"], v["lost_bid_cost_eur"]["base"])
            for c, v in ec["countries"].items()
        ),
        key=lambda r: -r[1],
    )
    funnel_counts = calls["funnel"]
    prop = load(MODEL / "propensity.json")
    tab = prop["table"]
    cv = crowd["views"]
    hist, w1, w2 = err_hist(cv["interval80"]["tenders"])
    # Typical chance given to the actual winner: exp(-log-loss), a geometric mean.
    ll = val["logloss"]
    models = [
        ("Random (1/n)", math.exp(-ll["uniform_1_in_n"]), True),
        ("Win-rate model", math.exp(-ll["historical_win_rate"]), False),
        ("Conditional logit", math.exp(-ll["strength_only"]), False),
        ("Logit + covariates", math.exp(-ll["primary"]), False),
        ("Logit + temperature", math.exp(-ll["primary_temperature"]), False),
    ]
    best = max(v for _, v, r in models if not r)
    coef = crowd["coefficients"]
    effects = [
        ("Open procedure", coef["open_procedure"]),
        ("Framework agreement", coef["framework"]),
        ("No estimate published", coef["estimate_missing"]),
        ("Engineering structures", coef["cpv_engineering"]),
        ("Price-only award", coef["price_only"]),
    ]
    movers = "".join(
        f'<li>{e(k)}<b class="{"up" if v > 0 else "down"}">{math.expm1(v):+.0%}</b></li>'
        for k, v in effects
    )

    # The table's dots: amber 10-20%, green 20%+. Actual bid rate on the test half.
    def pooled(lo: float, hi: float) -> tuple[float, int]:
        sel = [d for d in prop["calibration_test"] if lo <= d["band"][0] < hi]
        n = sum(d["pairs"] for d in sel)
        return sum(d["observed"] * d["pairs"] for d in sel) / n, n

    dots = [
        ("Amber dot", *pooled(0.1, 0.2)),
        ("Green dot", *pooled(0.2, 1.0)),
    ]
    base_rate = prop["bids_in_test"] / prop["pairs"]["test"]
    leads = calls["leads"]
    # The page is a quick read: the first three leads of each class, in list order.
    shown = [c for k in ("hot", "warm", "cold") for c in [x for x in leads if x["class"] == k][:3]]
    n_class = {k: sum(x["class"] == k for x in leads) for k in ("hot", "warm", "cold")}
    co_section = change_order_section(co)
    tc_section = corrections_section(tc)

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Brickanta Lead Classification</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230a142d'/%3E%3Cpath d='M8 11 24 5v16L8 27z' fill='%23ff1e00'/%3E%3C/svg%3E">
<meta name="description" content="What Swedish and European public construction tenders say about who wins, how crowded a tender will be, and which firms spend most on long shots.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Tektur:wght@400;500;600;700&family=Geist:wght@400;500;600&display=swap" rel="stylesheet">
<style>{STYLE}</style>
</head>
<body>
<div class="frame">
<header class="bar"><span class="mark"></span><span>brickanta-lead-classification</span>
<span class="week">Week of {e(short_date(signal["week"][0]))} – {
        e(short_date(signal["week"][1]))
    }</span></header>

{part(1, "Lead classification", "leads")}
<section class="title">
<dl class="key">
<dt><span class="badge hot">Hot</span></dt><dd>Just won · long shot · known buyer (on a new tender they will likely bid on)</dd>
<dt><span class="badge warm">Warm</span></dt><dd>Good odds ahead · winning less this year · busy year · many lost bids · high volume</dd>
<dt><span class="badge cold">Cold</span></dt><dd>Any of these angles, but under ~8 tenders a year</dd>
</dl>
<p class="keynote"><b>Shown:</b> 3 leads per class, out of {n_class["hot"]} Hot, {
        n_class["warm"]
    } Warm, {n_class["cold"]} Cold this week</p>
<p class="keynote"><b>New tenders:</b> published on TED {e(short_date(signal["from"]))} – {
        e(short_date(signal["to"]))
    }, open for bids this week</p>
<p class="keynote"><b>Bidding chance:</b> <span class="dot high"></span>20%+ <span class="dot mid"></span>10–20%
<span class="quiet">(a random company: {base_rate:.1%})</span></p>
<p class="keynote"><b>Lost bid cost:</b> industry rate {
        bid_cost_range(calls["market"])
    } of their median contract; as a share of value won: green under 2%, orange 2-5%, red above 5% (more than contractors usually earn)</p>
<p class="keynote"><b>Case study:</b> the Brickanta customer story to send: a direct competitor
(bid for the same tender), else a customer bidding for the same buyer (3+ of their tenders),
else one doing the same type of work (25%+ of their tenders).
<b>Intro via:</b> someone who can introduce you: a Brickanta customer that says it works for them, or
a Brickanta investor who works there.
Full list: {ref_counts(calls["funnel"])}</p>
<p class="keynote"><b>Scored on quality:</b> awarded for quality (method, organisation…) instead of lowest price</p>
</section>

<section class="list">
{lead_table(shown, calls["market"])}
{direct_refs(leads)}

</section>
</div>

<main>
{part(2, "How the lead list was built", "method")}
<h2 id="why">1. Why these companies</h2>
<p>Sweden publishes every bidder (72% of notices; other EU countries 8% or less), and
Brickanta is based in Stockholm.<br>
Data: <a href="https://docs.ted.europa.eu/api/latest/index.html">TED API</a>,
{e(market["period"])}.</p>
{funnel(funnel_counts, market)}

<h2>2. Predicting the winner</h2>
<p class="say">Past wins do not predict the next win.<br>No model beats random: with n bidders,
each has a ~1/n chance of winning.</p>
{
        steps(
            (
                "Build the models",
                "<ul><li><b>Win-rate model:</b> each company's past win rate, rescaled among the "
                "bidders</li>"
                "<li><b>Conditional logit</b> (Bradley-Terry): one strength score per company</li>"
                "<li><b>Conditional logit with covariates:</b> work-type fit, distance from home "
                "region, past bids with the buyer, rivals' size</li>"
                "<li><b>Same, with temperature scaling:</b> overconfidence corrected</li></ul>",
            ),
            (
                "Train the models",
                f"Fitted on 2024 ({val['tenders']['fit']} tenders).<br>Temperature fitted on 2025 "
                f"({val['tenders']['calibration']} tenders).",
            ),
            (
                "Test on 2026",
                "2026 was not used to train the models.<br>The models were tested on 2026: "
                f"<b>{val['tenders']['test']} tenders</b>.",
            ),
            (
                "Compare with 1/n",
                f"Chance given to the actual winner:<br>best model <b>{best:.1%}</b>, 1/n "
                f"<b>{models[0][1]:.1%}</b>.<br>No model beats 1/n, so the lead list uses 1/n.",
            ),
        )
    }
<div class="pair">
<figure><p class="fig-title">Wins of companies with 20+ bids</p>
{scatter_wins(acc["wins_vs_expected"])}</figure>
<figure><p class="fig-title">Model accuracy on 2026 tenders</p>
{model_bars(models)}</figure>
</div>

<h2>3. Forecasting the number of bids in a tender</h2>
<p class="say">Contractors lose money bidding on crowded tenders.<br>With n bidders the win
chance is ~1/n, so knowing n tells a contractor if a bid pays.<br>n can be forecast the day a
tender is published.</p>
<h3>Why {base["min_bidders"]}+ bidders is a long shot</h3>
<div class="rule">{
        steps(
            (
                "A bid pays if",
                math_(
                    frac("<mn>1</mn>", "<mi>n</mi>") + "<mo>&times;</mo><mtext>margin</mtext>"
                    "<mo>&ge;</mo><mtext>bid cost</mtext>"
                ),
            ),
            (
                "Industry data",
                f"<ul><li>Margin: <b>{pct(base['m'])}</b> of contract value</li>"
                f"<li>Bid cost: <b>{pct(base['c'], 1)}</b> of contract value</li></ul>"
                "Sources: bid cost, UK survey of 179 contractors (0.57%) and Swedish contractor"
                " interviews (0.5–1%); margin, Swedish contractors' median 2–3% "
                f"({doc('docs/model/thresholds.md', 'details')})",
            ),
            (
                "So",
                math_(
                    frac("<mn>1</mn>", "<mi>n</mi>")
                    + "<mo>&ge;</mo>"
                    + frac(f"<mn>{base['c'] * 100:.1f}%</mn>", f"<mn>{base['m'] * 100:.0f}%</mn>")
                    + "<mo>=</mo>"
                    + frac("<mn>1</mn>", f"<mn>{base['min_bidders'] - 1}</mn>")
                )
                + f"With typical industry figures a bid breaks even at about {base['min_bidders'] - 1} "
                f"bidders. With {base['min_bidders']}+ it loses money on average: a long shot.",
            ),
            numbered=False,
        )
    }</div>

{
        steps(
            (
                "Collect day-one data",
                "The model only uses what the notice says on publication day:<ul>"
                "<li>estimated value</li><li>procedure</li><li>framework or not</li>"
                "<li>award criteria</li><li>place</li><li>work type</li></ul>",
            ),
            (
                "Train the model",
                f"Trained on 2024-2025 ({num(crowd['train_notices'])} tenders).<br>"
                "Negative binomial: gives the chance of each number of bidders, and allows for counts "
                "that vary a lot from tender to tender.<br><br>"
                "Other models tested did not do better.",
            ),
            (
                "Test on 2026",
                f"{num(crowd['test_notices'])} tenders not used in training.<br>Pass rule fixed before "
                "the test (pre-registered): <b>passed</b>.<br>Error per tender: "
                f"<b>{crowd['secondary']['mae_model']:.1f}</b> bidders "
                f"({crowd['secondary']['mae_baseline']:.1f} using the average).",
            ),
            (
                "Output per tender",
                f"<ul><li>Expected number of bidders</li><li>Chance of {base['min_bidders']}+ "
                "bidders</li><li>Win chance = average of 1/n</li></ul>",
            ),
        )
    }
<div class="side">
<figure><p class="fig-title">Forecast range vs actual bidders, 2026 tenders</p>
<p class="key-in"><span><i style="background:var(--f1)"></i>forecast range (80%)</span>
<span><i style="background:var(--navy);height:2px"></i>forecast</span>
<span><i style="background:var(--navy);border-radius:50%"></i>actual</span>
<span><i style="background:var(--red);border-radius:50%"></i>outside range</span></p>
{dumbbell(cv["interval80"]["tenders"])}</figure>
<div class="col">
<div><p class="fig-title">What moves the number of bidders</p>
<ul class="movers">{movers}</ul></div>
<figure><p class="fig-title">How far off is the forecast?</p>
{hist}</figure>
</div>
</div>

<h2>4. Predicting who will bid</h2>
<p class="say">To detect if a lead will bid on a new tender, I trained a model to predict the
<i>bidding chance</i>.<br>It ranks the real bidder above a non-bidder
{round(prop["test"]["auc_table"] * 10)} times in 10.</p>
{
        steps(
            (
                "Sort companies into groups",
                "For each new tender, every known company falls into one of 16 groups by:<ul>"
                f"<li>earlier bids for this buyer ({', '.join(tab['rows_buyer_bids'])})</li>"
                f"<li>earlier bids on this work type in this region "
                f"({', '.join(tab['cols_work_region_bids'])})</li></ul>",
            ),
            (
                "Chance of bidding",
                "The bidding chance is computed for each group as the share of companies that "
                "actually bid in 2026 so far.",
            ),
            (
                "With a new tender",
                "Based on the tender, the contractor falls in one of the groups.<br>Then its bidding "
                "chance is the bidding chance of that group.",
            ),
            (
                "Results",
                "Groups measured on Jan-Jun 2026 and checked on Jul-Nov 2026.<br>"
                f"Ranks the real bidder above a non-bidder <b>{round(prop['test']['auc_table'] * 10)} "
                "out of 10</b> times.<br>"
                f"By chance a contractor bids on <b>{base_rate:.1%}</b> of tenders; with a green dot "
                f"<b>{dict((lab, r) for lab, r, _ in dots)['Green dot']:.0%}</b>, with an amber dot "
                f"<b>{dict((lab, r) for lab, r, _ in dots)['Amber dot']:.0%}</b>.<br>"
                "Simple rule (bid for this buyer before): "
                f"<b>{prop['simple_rule']['bid_rate']:.0%}</b>.",
            ),
        )
    }
<figure class="solo"><p class="fig-title">How often companies actually bid, by dot in the
table (Jul-Nov 2026)</p>
{dot_bars(dots, base_rate)}</figure>

<h2>5. Extending to the EU: what crowded tenders cost contractors</h2>
<p class="say">The lead classification approach was built on Sweden, but can be replicated
across Europe.<br>For example: {top_countries} put {top_share_lo:.0%}-{top_share_hi:.0%} of their
bids on crowded tenders (Sweden {swe_share:.0%}).<br>In 2025 the losing bids on them cost about
<b>&euro;{eu_loss["base"] / 1e6:,.0f}M</b> to prepare, in {len(ec["countries"])} EU countries.</p>
{
        steps(
            (
                "Value of one bid",
                math_(
                    frac("<mn>1</mn>", "<mi>n</mi>")
                    + "<mo>&times;</mo><mtext>margin</mtext><mo>&minus;</mo><mtext>bid cost</mtext>"
                )
                + f"Margin {pct(base['m'])}, bid cost {pct(base['c'], 1)} of contract value.",
            ),
            (
                "Cost of the losing bids",
                f"Bids on crowded tenders: <b>{eu_long_share:.0%}</b> of all bids.<br>"
                "Losing bidders × bid cost × contract value: "
                f"<b>&euro;{eu_loss['base'] / 1e6:,.0f}M</b> "
                f"(&euro;{eu_loss['optimistic'] / 1e6:,.0f}M-&euro;{eu_loss['conservative'] / 1e6:,.0f}M "
                f"at bid cost {bid_cost_range(calls['market'])}).",
            ),
            (
                "Replicate the lead list",
                "<b>Works anywhere:</b> crowding forecast and cost of losing bids.<br>"
                "<b>Needs extra data:</b> bidder names. TED lists them only in Sweden.",
            ),
        )
    }
<div class="pair">
<figure><p class="fig-title">Expected value of one bid</p>
{bid_value_bars(base["c"], base["m"])}</figure>
<figure><p class="fig-title">Share of bids on crowded tenders, 2025</p>
<p class="key-in">and what the losing bids cost to prepare</p>
{country_bars(country_rows)}</figure>
</div>

{co_section}

{tc_section}

</main>
<script>
document.documentElement.classList.add("js");
document.querySelectorAll("table.leads tr.row").forEach(function (r) {{
  r.addEventListener("click", function (ev) {{
    var a = ev.target.closest("a");
    if (a && !a.classList.contains("toggle")) return;
    ev.preventDefault();
    var rec = r.nextElementSibling, open = !rec.classList.contains("open");
    rec.classList.toggle("open", open);
    r.classList.toggle("open", open);
  }});
}});
var t = location.hash && document.getElementById(location.hash.slice(1));
if (t && t.classList.contains("rec")) {{
  t.classList.add("open");
  t.previousElementSibling.classList.add("open");
}}
</script>
</body>
</html>
"""
    # No en or em dashes anywhere on the page: plain hyphens.
    page = page.replace("–", "-").replace("—", "-")
    (OUTPUT / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote docs/output/index.html ({len(page) // 1024} KB)")


if __name__ == "__main__":
    main()
