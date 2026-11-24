<h1 align="center">tender-model</h1>

<p align="center">
  <em>Who wins public construction tenders, how crowded a tender will be, and which firms spend most on bids they are unlikely to win.</em><br>
</p>

<p align="center">
  <img alt="CI" src="https://github.com/St-Costa/tender-model/actions/workflows/ci.yml/badge.svg">
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/github/license/St-Costa/tender-model"></a>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
</p>

tender-model turns public EU procurement data (TED) into a go-to-market tool for construction. Sweden publishes every bidder on its public construction tenders; an auction model fitted to 1,508 of them, and to award data from six more countries, gives three findings and the outputs that follow from them.

## Findings

1. **Once the bidders are known, the winner is close to a draw among them.** A conditional logit with firm strengths (NumPyro) does not beat "1 in n" on 2026 tenders: +0.005 log-loss, 95% interval [−0.006, +0.015]. Firms that beat the odds in 2025 did not in 2026 (correlation 0.12).
2. **How many will bid is predictable on publication day.** A negative binomial model, specified and committed before it was run, beats the average on 1,020 tenders from 2026: +0.061 log score per tender, [0.026, 0.094].
3. **More bidders, lower winning bids.** Across seven EU countries the winning bid falls about 11% further below the buyer's estimate per doubling of bidders (median regression, slope −0.165 [−0.187, −0.144]).

From 1 and the cost of bidding follows a rule simple enough to say on a call: with a bid cost of 0.6% and a margin of 3%, a bid into a tender with six or more bidders is a long shot. 37% of Swedish bids are.

Full results: [docs/model/results.md](docs/model/results.md). Two-page summary: [docs/technical-note.md](docs/technical-note.md).

## Outputs

All in one static page, [docs/output/index.html](docs/output/index.html), rebuilt from the pipeline:

- **Account list and briefs:** firms with a habit of long shots, ranked by what those bids cost beyond their expected margin; national groups listed apart. One brief per firm, from its own tenders.
- **Weekly signal:** this week's Swedish construction tenders with expected bidders and who usually bids on them; every forecast stored to be scored later.
- **Europe:** the winning bid against the number of bidders, by country.
- **Appendix:** German change orders traced to the contract they change: which contractors and buyers have them, each firm against the share its buyers predict (Deutsche Bahn modifies far more often), causes and contract growth.

## Getting started

### Prerequisites

- [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 if missing)
- `make`
- Optional, for git hooks: [lefthook](https://lefthook.dev) (or `npx lefthook`), [gitleaks](https://github.com/gitleaks/gitleaks), Node.js for commitlint. All pinned in [.mise.toml](.mise.toml).

### Setup and checks

```bash
make setup                  # creates .venv and installs locked dependencies
npx --yes lefthook install  # once per clone: pre-commit and commit-msg hooks
make test                   # test suite
make lint                   # ruff lint + format check (src, tests, scripts)
make audit                  # vulnerability audit of the locked dependencies
```

### Reproduce the results

The full pipeline, from download to page, is in [docs/data/pipeline.md](docs/data/pipeline.md). Raw TED responses are cached in `data/` (gitignored); every number in the docs and on the page is generated from them.

## Project structure

```
.
├── src/tender_model/     # package: TED client, filters, identity, models, decision rule
├── scripts/              # pipeline steps (build data, run tests, build outputs)
│   └── exploration/      # feasibility scripts from before the build, not part of the pipeline
├── tests/                # pytest suite
├── docs/
│   ├── technical-note.md # two-page summary
│   ├── plan.md           # scope, what changed on the way, next steps
│   ├── data/             # TED data, pipeline, company status
│   ├── model/            # model, results, pre-registered tests, generated JSON
│   ├── output/           # the page, account list, briefs, weekly signal, forecasts
│   └── adr/              # architecture decision records
├── CLAUDE.md             # instructions for AI coding agents
└── Makefile, pyproject.toml, uv.lock
```

## Data

Source: [TED, Tenders Electronic Daily](https://ted.europa.eu), the EU public procurement journal, via its public search API and the eForms XML of each notice. Only notices above the EU thresholds are published there. What TED publishes and its pitfalls: [docs/data/ted.md](docs/data/ted.md).

## License

See [LICENSE](LICENSE).
