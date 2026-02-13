.PHONY: install test lint fmt

install:
	pip install -e ".[dev]"

test:
	pytest -v --tb=short

lint:
	ruff check .

fmt:
	ruff format .
