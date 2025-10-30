.PHONY: format lint test clean help

help:
	@echo "Available commands:"
	@echo "  make format     - Format code with black"
	@echo "  make lint       - Check code with ruff"
	@echo "  make test       - Run pytest tests"
	@echo "  make clean      - Remove cache and build artifacts"
	@echo "  make check      - Run lint and test (CI mode)"

format:
	@echo "Formatting code with black..."
	uv run black app tests

lint:
	@echo "Linting code with ruff..."
	uv run ruff check app tests

test:
	@echo "Running tests..."
	uv run pytest

check: lint test
	@echo "All checks passed!"

clean:
	@echo "Cleaning cache and artifacts..."
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name *.egg-info -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name ".coverage" -delete
	@echo "Cleaned!"
