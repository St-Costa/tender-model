# Entry points for tender-model. Thin wrappers around uv; keep in sync with
# the Commands table in CLAUDE.md (same commands, two audiences: humans/CI
# use `make`, agents use the table directly).

.PHONY: setup test test-one lint format audit clean help

setup: ## Create .venv (Python 3.12) and install locked dependencies, incl. dev group
	uv sync --frozen

test: ## Run the full test suite
	uv run pytest

test-one: ## Run a single test — usage: make test-one T=tests/test_x.py::test_name
	$(if $(T),,$(error T=<path::name> is required))
	uv run pytest $(T)

lint: ## Lint and check formatting (no changes)
	uv run ruff check src tests scripts
	uv run ruff format --check src tests scripts

format: ## Auto-format and apply safe lint fixes
	uv run ruff format src tests scripts
	uv run ruff check --fix src tests scripts

audit: ## Check locked dependencies for known vulnerabilities (pip-audit)
	@mkdir -p tmp
	uv export --frozen --no-emit-project --format requirements-txt -o tmp/audit-requirements.txt >/dev/null
	uv run pip-audit --disable-pip -r tmp/audit-requirements.txt

clean: ## Remove caches and build artifacts
	rm -rf .pytest_cache .ruff_cache build dist tmp
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +

help: ## List available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "%-12s %s\n", $$1, $$2}'
