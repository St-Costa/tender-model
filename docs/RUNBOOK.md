# Runbook

The project runs as a static page on GitHub Pages, rebuilt from the
pipeline and committed. There is no server, database or secret to operate.

## Refresh the page

Automatic: `.github/workflows/weekly.yml` runs every Monday at 05:00 UTC
(and by hand: Actions → Weekly refresh → Run workflow). It reads the frozen
database `data/ted.duckdb`, downloads the new TED notices, rebuilds parts
1, 2 and 4 and the page, runs `make lint test`, commits `docs/output/` and
`docs/model/` and publishes. Part 3 (change orders) needs the monthly bulk
packs and is refreshed only by the full pipeline
([data/pipeline.md](data/pipeline.md)) on a machine with the TED cache.

## Deploy

`.github/workflows/pages.yml` publishes `docs/output/` on every push to
`main` that changes it, or by hand (Actions → Pages → Run workflow). It
publishes the committed files as they are; nothing is rebuilt in CI.

## Roll back

Revert the commit that changed `docs/output/` and push; the Pages workflow
publishes the previous page.

## Known failure modes

- **TED rate limit (HTTP 429).** The client backs off and retries
  sequentially ([data/ted.md](data/ted.md)); a run that still fails can be
  restarted, cached responses are not downloaded again.
- **Missing input.** `build_page.py` exits if a generated JSON file is
  missing, instead of printing an empty section; rerun the step that
  writes it ([data/pipeline.md](data/pipeline.md)).
- **Weekly run failed.** GitHub sends an e-mail; the page stays at the
  previous week. Re-run the workflow; most failures are TED rate limits.
- **First Pages deploy right after enabling Pages** can fail with "No
  artifacts named github-pages"; re-run the workflow.
