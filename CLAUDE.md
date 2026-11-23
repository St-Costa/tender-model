# CLAUDE.md

Instructions for Claude Code (and other AI coding agents that read this file) when working in this repository.

## Project overview

tender-model is a go-to-market tool built on public EU procurement data (TED, the EU's Tenders Electronic Daily), as a working prototype for Brickanta's go-to-market team (Brickanta builds AI agents for construction: tender, contract and change-order analysis). It turns a mathematical model of construction tenders into who to call, why, and when. It has three parts:

1. **Main part (Sweden):** a bid-win model on Swedish construction tenders, where TED lists every bidder. Outputs: a prioritised account list, one-page account briefs, and a weekly signal on newly published tenders. All of it answers who to call, why, and when.
2. **European extension:** the same auction model read through order statistics. It predicts the winner's discount as a function of ln(n bidders) and gives a map of bid dispersion by country and segment.
3. **Demo:** a "variant radar" on German contract modifications (public change orders).

**Read before working:** [docs/plan.md](docs/plan.md) (scope and 8-day plan), [docs/data/ted.md](docs/data/ted.md) (TED API, coverage, pitfalls, filters, company identity, reference numbers), [docs/model/README.md](docs/model/README.md) (the model layer by layer).

A typical change is "done" when it runs on real TED data, is covered by tests where it encodes a rule (filters, linking, model maths), and `make lint test` pass.

## Tech stack

- Language: Python 3.12 (pinned below 3.13 for JAX/NumPyro, see [ADR 0003](docs/adr/0003-python-uv-duckdb-numpyro.md))
- Package manager: uv (`pyproject.toml` + committed `uv.lock`)
- Data: DuckDB over local files in `data/` (gitignored, regenerated from the TED API)
- Modelling: NumPyro on JAX (hierarchical Bayesian models), NumPy/SciPy
- Test framework: pytest (`tests/`)
- Lint/format tooling: ruff (lint + format)
- Deploy target: none yet (planned: a generated static page refreshed weekly)

## Commands

| Task | Command |
|---|---|
| Install deps | `make setup` (`uv sync --frozen`) |
| Run tests | `make test` (`uv run pytest`) |
| Run a single test | `make test-one T=tests/test_environment.py::test_package_imports` |
| Lint (+ format check) | `make lint` |
| Format | `make format` |
| Dependency audit | `make audit` (pip-audit on `uv export` of the lockfile) |
| Add a dependency | `uv add <pkg>` (dev: `uv add --group dev <pkg>`), then `make audit` |
| Run a script | `uv run python -m tender_model...` / `uv run python scripts/...` |
| Activate git hooks | `npx --yes lefthook install` (once per clone) |
| Build / type-check | n/a (no build artifact; no type gate yet) |

## Conventions

- Follow the style already present in the file you're editing over any external style guide.
- Prefer editing existing files over creating new ones.
- No speculative abstractions: build what's asked, not what might be needed later.
- Keep functions/files close to the size and shape of neighboring code in the same directory.
- Comment only where the *why* isn't obvious from the code itself.
- Lean on dependencies already in the project before writing your own implementation or adding a new package; don't assume a library lacks a capability without checking its docs/types first.
- Prefer established, well-maintained libraries over reimplementing common functionality yourself — but only when doing so actually reduces overall complexity or improves reliability, not by default.
- **Language:** everything in this repository is in English: code, comments, commits, docs, deliverables. (The maintainer may talk to agents in Italian.)
- **This repository is shown to Brickanta.** Nothing private goes in it: no notes about people, hiring or positioning. Write as for an external reader.
- **No invented numbers.** Every figure shown in output or docs is computed from data. Illustrative values are labelled as examples. Assumptions (cost of a bid, margin) are explicit parameters with a sensitivity range.
- **Scope:** as in [docs/plan.md](docs/plan.md). The project does not give bid pricing advice and does not re-implement Brickanta's product; new ideas outside the plan are proposed to the maintainer, not implemented.
- **TED API etiquette:** sequential requests with pause and backoff on 429 (parallel requests get rate-limited); cache raw responses under `data/raw/` so analysis never re-downloads.
- **Exploration vs package:** `scripts/exploration/` holds throwaway feasibility scripts (excluded from ruff); reusable logic goes in `src/tender_model/` with tests.

## Autonomy: two-way doors swing freely

Walk through two-way doors and show the user after. Stop at one-way doors. If the user's answer would be a rubber stamp, don't ask. If running something could answer the question, run it instead. Save questions for taste and product calls only the user can make — one at a time, with your recommendation, using the harness's built-in question tool if it has one (e.g. `AskUserQuestion` in Claude Code). "No" is an acceptable answer too.

Once the user opens a one-way door, it stays open for that work, including for any subagent you hand it to — pass the approval along by quoting the user verbatim. Come back only if the door turns out to be different from the one that was opened: more at stake than the user was told, a check failing, something they didn't know about.

- **Two-way door** — a decision you can walk back through: code, branches, PRs, test data, dev infra.
- **One-way door** — one you can't: prod data, deploys to users, force-pushing a shared branch, deleting what you didn't make, a message sent to another person. In this repo, everything under [What not to touch without asking](#what-not-to-touch-without-asking) is also treated as a one-way door, even where it's technically reversible.
- **Rubber stamp** — a question whose only sensible answer is yes. Asking it costs the user a round trip and teaches nothing.

## Testing expectations

- New behavior needs a test. Bug fixes need a regression test.
- Run the full test suite before considering a task done; do not just run the one test you wrote.
- Do not weaken or delete a test to make it pass.

### Testing philosophy: coverage by risk, not by percentage

Write as many tests as are *useful* — which is not the same as as many as possible. Apply the same judgment here you'd apply to production code: more tests are only better when each one earns its place.

**Prioritize tests for:**

- Business logic and domain rules — anything encoding "what the product is supposed to do."
- Edge cases: empty inputs, boundary values, concurrent access, malformed data from external sources.
- Every bug fix gets a regression test that fails without the fix and passes with it.
- Code with non-obvious behavior — anything a future reader (human or agent) could plausibly get wrong when modifying it.
- Integration points: anywhere this codebase talks to a database, external API, queue, or filesystem, since these are where real bugs hide and unit tests alone won't catch them.

**Deprioritize or skip tests for:**

- Trivial getters/setters, simple pass-through functions, and framework/library code you don't own.
- Generated code.
- Restating the implementation in test form (a test that just mirrors the function body line-for-line catches nothing).

**Anti-goals — these count against you, not for you:**

- Padding a coverage number with low-value tests (e.g. asserting a constructor doesn't throw) instead of covering actual risk.
- One giant test asserting many unrelated things — prefer focused tests with one clear failure reason each.
- Tests so tightly coupled to implementation details that a harmless refactor breaks them. Test behavior/contracts, not internals.
- Flaky tests left in place "for coverage." A flaky test is worse than no test — fix it or delete it.

When in doubt about whether a test is worth writing, ask: *if this broke, would an existing test catch it, and would that failure be useful signal?* If not, write it. If a test wouldn't tell you anything you don't already know, skip it.

## Implicit state machines

State spread across independent flags, nullable fields, or loosely-related enums is an implicit state machine. It lets impossible states exist (`isLoading && isError`), scatters transition rules across callers, and hides bugs in retry/cancel/timeout/partial-failure paths. Prefer one explicit state value — enum, discriminated union, sealed class, status column — with named states and transitions owned by one function.

- **Check on every commit.** Any change that touches stateful behavior (a lifecycle, status, wizard, request, job, upload, payment, entity with phases) gets a detection pass before it is staged. This is part of the self-review in [docs/ai/review-checklist.md](docs/ai/review-checklist.md); the heuristics are in [docs/ai/implicit-state-machines.md](docs/ai/implicit-state-machines.md).
- **Fix what you touch.** If your change adds to or edits an implicit machine, either migrate it to an explicit state in the same change or record it in [docs/state-machines/README.md](docs/state-machines/README.md) with why it was left as-is. Do not silently add another flag.
- **One source of truth.** Derive booleans (`isLoading = state === 'loading'`) instead of storing them; attach data to the state that owns it so illegal combinations cannot be constructed.
- **Centralize transitions.** One function/reducer owns `(state, event) -> state`; invalid transitions fail loudly instead of silently no-op.
- **Don't over-model.** A single local boolean, or a two-state flag that never interacts with other state, is fine. The threshold is in the full guide.
- **Record identified machines** in [docs/state-machines/README.md](docs/state-machines/README.md), including ones deliberately left implicit (`deferred`, with a reason).

## Dependency & supply-chain security

Every new dependency is code you didn't write, running with the same access as the rest of the project. Treat adding or upgrading one as a decision, not a formality:

- Before adding a new dependency, check: is it actively maintained (recent releases, not abandoned), reasonably popular/scrutinized for what it does, and does its permission/access footprint match what the task actually needs? Prefer a well-maintained library already used elsewhere in the project over a new one that does almost the same thing.
- Before adding **or** upgrading a dependency, run this stack's audit command (see `Dependency audit` in the Commands table — e.g. `npm audit`, `pip-audit`, `cargo audit`, `govulncheck`, `bundler-audit`) and don't introduce a new high/critical finding. If the audit command is ever broken, say so and fix it rather than skipping the check silently.
- Pin dependency versions the way the ecosystem's convention expects (lockfile committed, exact/pinned versions for CI tooling) so installs are reproducible and not silently pulling in a newer, unaudited version.
- Never pipe a remote script straight into a shell (`curl … | sh`), install from an untrusted/unofficial registry or URL, or add a dependency solely to save writing a few lines of code that don't warrant the added supply-chain surface.
- If an audit tool flags an existing dependency, don't silently ignore or suppress it — report the finding to the user and propose a fix (upgrade, patch, or documented exception) rather than deciding alone to accept the risk.

This applies to transitive dependencies pulled in incidentally (e.g. via a new direct dependency) just as much as ones added directly.

See [docs/ai/cicd-security.md](docs/ai/cicd-security.md) for the equivalent concerns in CI/CD pipeline configuration (Actions/jobs, not application dependencies).

## Git & PR conventions

### Commit automatically, without being asked

In this repository, committing is part of finishing a unit of work — you do not need explicit permission to run `git commit`, and you should not wait to be told. This overrides the general default of only committing when asked. A local commit is a two-way door ([Autonomy](#autonomy-two-way-doors-swing-freely)); pushing to or rewriting a shared branch is not.

- **When to commit**: after each logically complete, working change — a bug fixed, a feature/sub-feature working, a refactor landed, docs updated to match a code change. Don't commit broken or half-finished work; don't bundle unrelated changes into one commit; don't wait for an entire multi-step task to finish if it contains several independent complete steps along the way.
- **What to do instead of asking first**: commit, then tell the user what you committed and why, in one line (e.g. "Committed as `abc1234`: fix null check in parser"). Report after, don't ask before.
- **Scope stays local**: this permission covers local commits only. Never push, force-push, rebase published history, or amend an existing commit without being explicitly asked — those remain confirm-first actions per the repo's normal safety rules.
- **Staging discipline still applies**: review what's staged before committing (`git status`/`git diff`), stage specific files rather than `git add -A`/`.` when unrelated changes are present, and check for secrets before committing anything that looks like it might contain them.
- **State check before committing**: if the staged diff touches stateful behavior, run the pass in [docs/ai/implicit-state-machines.md](docs/ai/implicit-state-machines.md) — migrate what's in scope or record it in [docs/state-machines/README.md](docs/state-machines/README.md).
- **Exceptions** — do not auto-commit:
  - Mid-edit or exploratory work that doesn't yet build/pass tests.
  - Changes to `.github/workflows/`, other CI/CD config, or anything else listed under "What not to touch without asking" below — confirm first even for a commit.
  - If the user has asked you to hold changes uncommitted (e.g. for their own review before it enters history).

### Commit message format

```
<type>(<scope>): <summary, imperative mood, no trailing period>

<body — optional, wrap ~72 cols, explain *why* not *what*>
```

- `type`: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`, `style`, `build`, `ci`
- `scope`: optional, the affected area (module/package/feature name)
- Summary: imperative ("add", not "added"/"adds"), under ~72 chars, describes the change from the reader's perspective, not the process ("fix off-by-one in pagination", not "fixed bug")
- Body: only when the summary alone doesn't explain *why* — link an issue/ADR if relevant. Skip it for small, self-explanatory changes.
- One logical change per commit. If you're using "and" to describe the diff, it's probably two commits.

### Branching and PRs

- Branch naming: `feature/short-description`, `fix/short-description`. Solo work happens on `main` with small commits; use a branch for anything experimental.
- Keep PRs scoped to one logical change. Explain *why* in the PR description, not just *what*.
- Do not commit secrets, credentials, or `.env` files. See `.gitignore`.

## What not to touch without asking

- CI/CD workflow files (`.github/workflows/`) — changes here affect every future PR.
- Anything under `docs/adr/` — these are historical records, not living docs; add a new ADR instead of editing an old one.
- `.claude/settings.json`, `lefthook.yml`, `.gitleaks.toml`, `commitlint.config.js` — these govern what Claude itself is permitted to do and what gets checked before a commit lands; loosening them is a trust decision for the user to make, not the agent.
- Publishing anything outside this machine (creating/pushing a GitHub repo, deploying a page): ask first.

## Architecture notes

Planned pipeline (built day by day per the plan): TED API → `data/raw/` (cached JSON/XML) → cleaning and entity linking in DuckDB → models (bid-win conditional logit with partial pooling; bid dispersion by segment; participation) → outputs (account list, briefs, Europe chart, weekly signal, variant radar) → static page.

See [docs/adr/](docs/adr/) for the reasoning behind major architectural decisions.

## Documentation

When a change needs user-facing or developer-facing documentation (not just code comments), organize it by feature/domain area: `docs/<feature-name>/` rather than by document type. Update docs in the same commit/PR as the code change they describe — don't defer it. See [docs/DOCUMENTATION_GUIDE.md](docs/DOCUMENTATION_GUIDE.md) for the full structure and when a feature earns its own doc vs. a section in an existing one.

## Before considering a task done

Run through [docs/ai/review-checklist.md](docs/ai/review-checklist.md) — it consolidates the checks scattered across this file into one pass, including the implicit state machine check.

## Keeping this file useful

This file should describe the *current* state of the project, not its history. When you make a change that invalidates something above (a new command, a changed convention, a new "don't touch" area), update this file in the same PR. See [docs/ai/maintaining-claude-md.md](docs/ai/maintaining-claude-md.md) for guidance.
