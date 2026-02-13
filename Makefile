.PHONY: install test lint fmt

SKILL_DIR := skills/drawio-svg-skill

install:
	pip install -e ".[dev]"

test:
	pytest -v --tb=short

lint:
	ruff check $(SKILL_DIR)/scripts/ tests/

fmt:
	ruff format $(SKILL_DIR)/scripts/ tests/
