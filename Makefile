.PHONY: format lint test clean help test_manual_run

help:
	@echo "Available commands:"
	@echo "  make format          - Format code with black"
	@echo "  make lint            - Check code with ruff"
	@echo "  make test            - Run pytest tests"
	@echo "  make clean           - Remove cache and build artifacts"
	@echo "  make check           - Run lint and test (CI mode)"
	@echo "  make test_manual_run - Manual API testing (session create -> /run -> delete)"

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

test_manual_run:
	@echo "Manual API Testing Sequence"
	@echo "============================"
	@echo ""
	@echo "Step 1: Creating session..."
	@curl -X POST http://127.0.0.1:8000/apps/app/users/tester-1/sessions \
		-H "Content-Type: application/json" \
		-d '{"session_id": "session-123"}' 2>/dev/null | jq . || echo "Failed to create session. Is the server running on http://127.0.0.1:8000 ?"
	@echo ""
	@echo "Step 2: Sending message to /run endpoint..."
	@curl -X POST http://127.0.0.1:8000/run \
		-H "Content-Type: application/json" \
		-d '{"app_name": "app", "user_id": "tester-1", "session_id": "session-123", "new_message": {"role": "user", "parts": [{"text": "Salut veut tu un café ? repond en une phrase. Ne dit pas Euh"}]}}' 2>/dev/null | jq . || echo "Failed to send message"
	@echo ""
	@echo "Step 3: Deleting session..."
	@curl -X DELETE http://127.0.0.1:8000/apps/app/users/tester-1/sessions/session-123 \
		-H "Content-Type: application/json" 2>/dev/null | jq . || echo "Failed to delete session"
	@echo ""
	@echo "Manual testing complete!"
