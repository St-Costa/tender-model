# Runbook

The project runs as a static page on GitHub Pages, rebuilt from the
pipeline and committed. There is no server, database or secret to operate.

## Refresh the page

Weekly, from a machine with the TED cache in `data/` (commands in
[output/README.md](output/README.md#refresh-weekly)):

1. Run the weekly scripts, then `scripts/build_page.py`.
2. `make lint test`.
3. Commit `docs/output/` and push to `main`.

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
- **First Pages deploy right after enabling Pages** can fail with "No
  artifacts named github-pages"; re-run the workflow.
