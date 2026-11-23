# ADR 0003: Python with uv, DuckDB and NumPyro

- Status: accepted
- Date: 2026-11-23

## Context

The project downloads public procurement notices from the TED API, cleans and links them (tenders, bids, companies, contract modifications), fits a hierarchical Bayesian bid-win model, and publishes account briefs for a sales team. It is built by one person in about eight working days, so the stack must be quick to set up, reproducible, and standard enough that a reviewer can run it with one command.

## Decision

- **Python 3.12**, pinned in `.python-version` and `.mise.toml`. Not 3.13+: JAX and NumPyro wheels lag new Python releases.
- **uv** for environments, locking and running (`uv.lock` committed, `uv sync --frozen` in setup and CI).
- **DuckDB** as the local analytical store: SQL over Parquet/JSON files without running a server.
- **NumPyro** (on JAX) for the hierarchical models (conditional logit with partial pooling, dispersion by segment). NUTS sampling is fast enough on a laptop for ~2,000 tenders and ~1,000 firms.
- **NumPy/SciPy** for closed forms and order-statistics constants.
- **ruff** for lint and format, **pytest** for tests, **pip-audit** on the exported lockfile for dependency audit.

## Alternatives considered

- **Stan (CmdStanPy):** the reference for Bayesian modelling, but needs a C++ toolchain and compilation per model; slower iteration for a one-week project.
- **PyMC:** comparable to NumPyro; NumPyro was chosen for faster sampling on JAX and simpler vectorised likelihoods for variable-size choice sets.
- **pandas / Polars as the main store:** DuckDB covers joins and aggregations in SQL; a dataframe library can be added later if a step needs it.
- **pip + venv:** works, but no lockfile by default; uv gives reproducible installs and is faster.

## Consequences

- One command (`make setup`) gives a working environment; CI mirrors it.
- JAX adds a heavy dependency tree; the environment smoke test in `tests/test_environment.py` catches a broken install early.
- Python is pinned below 3.13 until JAX/NumPyro support is verified on newer versions.
