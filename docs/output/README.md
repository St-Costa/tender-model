# Static page: regenerate and host

The demo page is one self-contained file, `index.html` in this directory:
no JS, no CDN, no build step. All figures come from the JSON files next
to it (`accounts.json`, `europe.json`, `radar.json`, `weekly_signal.json`,
`validation.json`, `hierarchical.json`).

## Regenerate (unattended)

```bash
uv run python scripts/build_dataset.py --all   # download + DuckDB (minutes)
uv run python scripts/validate_model.py        # gate numbers
uv run python scripts/europe_dispersion.py     # Europe numbers
uv run python scripts/fit_hierarchical.py --warmup 300 --samples 300  # intervals
uv run python scripts/build_accounts.py --top 30
uv run python scripts/build_radar.py
uv run python scripts/weekly_signal.py
uv run python scripts/build_page.py            # writes index.html
```

## Host (example: Tailscale funnel on your server)

```bash
cd docs/output && python3 -m http.server 8080
tailscale funnel 8080
```

Share the funnel URL. To refresh weekly, re-run the chain (or everything
except `--all`, reusing `data/raw/`) and re-publish.
