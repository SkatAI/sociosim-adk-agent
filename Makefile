.PHONY: format lint test test_live clean help test_manual_run check docker-build docker-run docker-up docker-up-detached docker-down docker-logs

IMAGE_NAME ?= adk-agent
IMAGE_TAG ?= local

help:
	@echo "Available commands:"
	@echo ""
	@echo "Code quality:"
	@echo "  make format          - Format code with black"
	@echo "  make lint            - Check code with ruff"
	@echo "  make check           - Run lint and test (CI mode)"
	@echo ""
	@echo "Testing:"
	@echo "  make test            - Run unit tests (SAFE - no API costs, ~0.1s)"
	@echo "  make test_live       - Run unit + live validation tests (⚠️ COSTS MONEY if server running)"
	@echo "  make test_manual_run - Manual API testing with curl (⚠️ COSTS MONEY)"
	@echo ""
	@echo "Containers:"
	@echo "  make docker-build    - Build Docker image via docker compose"
	@echo "  make docker-run      - Run image locally with .env.local"
	@echo "  make docker-up       - Start docker compose stack (builds if needed)"
	@echo "  make docker-up-detached - Start docker compose stack in background"
	@echo "  make docker-down     - Stop docker compose stack"
	@echo "  make docker-logs     - Tail docker compose logs"
	@echo ""
	@echo "Maintenance:"
	@echo "  make clean           - Remove cache and build artifacts"

format:
	@echo "Formatting code with black..."
	uv run black app tests

lint:
	@echo "Linting code with ruff..."
	uv run ruff check app tests

test:
	@echo "Running unit tests (safe - no API costs)..."
	@echo "⚠️  Live validation tests are SKIPPED to prevent accidental API costs"
	SKIP_LIVE_TESTS=true uv run pytest

test_live:
	@echo "Running ALL tests including live validation (⚠️ WARNING: WILL INCUR COSTS IF SERVER IS RUNNING)"
	@echo ""
	@echo "Make sure the ADK server is NOT running unless you want to pay for API calls."
	@echo "Server started with: make docker-up"
	@echo ""
	@read -p "Press Enter to continue (Ctrl+C to cancel)..." dummy
	REQUIRE_LIVE_TESTS=true SKIP_LIVE_TESTS=false uv run pytest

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
		-d '{"session_id": "session-123", "state": {"agent_id": "11111111-1111-1111-1111-111111111111"}}' 2>/dev/null | jq . || echo "Failed to create session. Is the server running on http://127.0.0.1:8000 ?"
	@echo ""
	@echo "Step 2: Sending message to /run endpoint..."
	@curl -X POST http://127.0.0.1:8000/run \
		-H "Content-Type: application/json" \
		-d '{"app_name": "app", "user_id": "tester-1", "session_id": "session-123", "agent_id": "11111111-1111-1111-1111-111111111111", "new_message": {"role": "user", "parts": [{"text": "Salut veut tu un café ? repond en une phrase. Ne dit pas Euh"}]}}' 2>/dev/null | jq . || echo "Failed to send message"
	@echo ""
	@echo "Step 3: Deleting session..."
	@curl -X DELETE http://127.0.0.1:8000/apps/app/users/tester-1/sessions/session-123 \
		-H "Content-Type: application/json" 2>/dev/null | jq . || echo "Failed to delete session"
	@echo ""
	@echo "Manual testing complete!"

docker-build:
# 	@echo "Building Docker image $(IMAGE_NAME):$(IMAGE_TAG)..."
# 	docker build -t $(IMAGE_NAME):$(IMAGE_TAG) .
	docker compose  --env-file .env.local  build

docker-run:
	@echo "Running $(IMAGE_NAME):$(IMAGE_TAG) with .env.local..."
	docker run --rm -p 8000:8000 --env-file .env.local $(IMAGE_NAME):$(IMAGE_TAG)

docker-up-detached:
	@echo "Starting docker compose stack..."
	docker compose --env-file .env.local up -d

docker-up:
	@echo "Starting docker compose stack..."
	docker compose --env-file .env.local up --build

docker-down:
	@echo "Stopping docker compose stack..."
	docker compose --env-file .env.local down

docker-logs:
	@echo "Tailing docker compose logs (Ctrl+C to stop)..."
	docker compose --env-file .env.local logs -f adk-agent
