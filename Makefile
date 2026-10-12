PKG  := generators
REPO := onedata-errors

# ctool regenerates errors with this image's system python3 (see `builder-check`)
BUILDER_IMAGE := onedata/builder:2202-2
# `erlang` must run without uv — ctool calls it with the builder's python3 (PYTHON=python3)
PYTHON ?= python3

UID := $(shell id -u)
GID := $(shell id -g)

.DEFAULT_GOAL := help
.PHONY: help sync format format-check static-analysis type-check lint test check builder-check \
        erlang clean

# no TERM when ctool runs `make erlang` in the builder
bold := $(shell tput bold 2>/dev/null)
normal := $(shell tput sgr0 2>/dev/null)
blue := $(shell tput setaf 4 2>/dev/null)

define print_target
	@echo ""
	@echo "$(blue)$(bold)$@:$(normal)"
endef

# `make help` groups targets by `##@ section` banners and lists each `target: ## description`.
help:
	@awk 'BEGIN{FS=":.*## "} /^##@ /{printf "\n%s:\n",substr($$0,5)} /^[a-z][a-zA-Z0-9_-]*:.*## /{printf "  %-20s %s\n",$$1,$$2}' $(MAKEFILE_LIST)

##@ dev

sync: ## install deps into .venv
	$(call print_target)
	uv sync

format: ## ruff autofix + format
	$(call print_target)
	uv run ruff check --fix .
	uv run ruff format .

format-check: ## ruff format --check (CI gate)
	$(call print_target)
	uv run ruff format --check . || (echo "Code failed Ruff format checking. Please run 'make format' before committing your changes."; exit 1)

static-analysis: ## ruff check
	$(call print_target)
	uv run ruff check .

type-check: ## mypy
	$(call print_target)
	uv run mypy $(PKG)

lint: format-check static-analysis type-check ## format-check + static-analysis + type-check
	@:

test: ## pytest (+ coverage, junit for CI)
	$(call print_target)
	uv run pytest --cov=$(PKG) --cov-report=term-missing --junitxml=$(REPO)-tests-results.xml

check: lint test ## lint + test
	@:

builder-check: ## generate with the builder image's python3 and compare with the .venv output
	$(call print_target)
	@set -e; tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; \
	docker run --rm -v $(CURDIR):$(CURDIR) -w $(CURDIR) -u $(UID):$(GID) $(BUILDER_IMAGE) \
		python3 -m generators.erlang.gen_erl; \
	mv generated "$$tmp/builder"; \
	uv run python -m generators.erlang.gen_erl; \
	diff -r "$$tmp/builder" generated && echo "builder output matches"

##@ generating

erlang: ## generate Erlang code into generated/erlang
	$(PYTHON) -m generators.erlang.gen_erl

##@ housekeeping

clean: ## remove generated code, tool caches and test results
	rm -rf generated .ruff_cache .mypy_cache .pytest_cache .coverage $(REPO)-tests-results.xml
	@find . -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
