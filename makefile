.PHONY: help install-uv docs docs-screenshots doc-deploy release studio studio-serve studio-test layers duplicates test test-all test-changed
.DEFAULT_GOAL := help

# Define the version of uv you want to install
UV_VERSION = 0.5.20

# Platform detection
ifeq ($(OS),Windows_NT)
	@echo "Windows platform detected"
	PLATFORM = windows
	INSTALL_CMD = curl -LsSf https://astral.sh/uv/$(UV_VERSION)/install.sh | sh
else
	UNAME_S := $(shell uname -s)
	ifeq ($(UNAME_S),Linux)
		PLATFORM = linux
		INSTALL_CMD = wget -qO- https://astral.sh/uv/$(UV_VERSION)/install.sh | sh
	else ifeq ($(UNAME_S),Darwin)
		@echo "Darwin / Mac platform detected"
		PLATFORM = darwin
		INSTALL_CMD = curl -LsSf https://astral.sh/uv/$(UV_VERSION)/install.sh | sh
	else
		$(error Unsupported platform: $(UNAME_S))
	endif
endif


help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install-uv: ## Install uv project and packages manager
	@echo " ⏺ Checking uv installation..."
	@current_version=$$(if command -v uv >/dev/null 2>&1; then uv --version 2>/dev/null || echo "not_installed"; else echo "not_installed"; fi); \
	echo "UV version: $$current_version"; \
	echo "Expected version: $(UV_VERSION)"; \
	if [ "$$current_version" = "not_installed" ]; then \
		echo "uv is not installed. Installing version $(UV_VERSION)..."; \
		$(INSTALL_CMD); \
	elif echo "$$current_version" | grep -q "$(UV_VERSION)"; then \
		echo "uv is already installed with the correct version ($$current_version)."; \
	else \
		echo "Current version ($$current_version) does not match $(UV_VERSION). Updating..."; \
		$(INSTALL_CMD); \
	fi; \
	echo "uv installation/update complete."

format: ## Format code consistently
	ruff format

lint: ## Clean code or warn user
	ruff format
	ruff check . --fix

layers: ## Fail on an import going up braidpy's areas (pyproject.toml's importlinter)
	uv run --with import-linter==2.17 lint-imports

duplicates: ## Fail on code copied rather than shared (Python and JavaScript)
	uv run --with pylint==4.1.3 pylint --disable=all --enable=duplicate-code \
		--min-similarity-lines=6 --ignore-imports=yes --ignore-docstrings=yes \
		--ignore-comments=yes --ignore-signatures=yes src
	cd web && npx --yes jscpd@4.3.0 --min-lines 8 --min-tokens 60 \
		--format javascript --threshold 0 --reporters console \
		--ignore "**/node_modules/**,**/site/**" .

test: ## The quick tests, in parallel: all but those marked slow (about 2 minutes)
	uv run pytest tests -n auto --dist loadfile -m "not slow"

test-all: ## Every test, the slow ones too (as CI runs them daily)
	uv run pytest tests -n auto --dist loadfile

test-changed: ## Only the tests touching code changed since they last ran (pytest-testmon)
	uv run pytest tests --testmon

typecheck: ## Check type annotations
	uv run mypy src tests

studio: ## Build Braid Studio, the web page, in web/site
	cd web && npm install
	uv run python web/build.py

studio-serve: ## Serve Braid Studio at http://localhost:8000
	python3 -m http.server -d web/site 8000

studio-test: ## Make a braid of every kind in Braid Studio, in a browser
	uv run --with playwright python web/smoke_test.py

# Step 1: Run code with tracing
autotype:
	uv run monkeytype run -m pytest tests
	monkeytype list-modules | xargs -n1 monkeytype apply


coverage: ## Launch coverage test
	coverage run -m pytest tests
	coverage html --omit="*/test*"

docs: ## Build the documentation in docs/build/html (Sphinx, from the dev group)
	@python3 web/docs_screenshots.py --check | tail -n 1
	cd docs && uv run make html

docs-screenshots: studio ## Take the documentation's pictures of Braid Studio again (docs/screenshots.toml)
	uv run --with playwright python web/docs_screenshots.py

doc-deploy: docs ## Publish a release's docs by hand, from main, under its tag (CI does it when tagged)
	@branch=$$(git rev-parse --abbrev-ref HEAD); \
	if [ "$$branch" != "main" ]; then \
		echo "From main only: develop's and each pull request's are published by docs.yml."; \
		exit 1; \
	fi; \
	tag=$$(git describe --tags --abbrev=0); \
	.github/gh_pages.sh "$$tag" docs/build/html "Documentation of $$tag"

release: ## Tag main with pyproject.toml's version and push it: release.yml publishes it on PyPI
	scripts/release.sh

demo: ## Launch an interactive demo
	uv run examples/interactive_demo.py






