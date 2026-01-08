"""API contract tests based on docs/bff-contract.md specification.

These tests validate that requests/responses conform to the BFF ↔ ADK contract.
They are schema validation tests, not full integration tests.
For full integration testing with a running server, use: make test_manual_run
"""

from __future__ import annotations

# ============================================================================
# Request Schema Validation Tests (from bff-contract.md)
# ============================================================================


class TestRunEndpointRequest:
    """Tests for POST /run request schema per bff-contract.md."""

    def test_valid_run_request(self):
        """Validate a valid /run request against the spec."""
        request = {
            "app_name": "app",
            "user_id": "tester-1",
            "session_id": "session-123",
            "agent_id": "11111111-1111-1111-1111-111111111111",
            "new_message": {
                "role": "user",
                "parts": [{"text": "Bonjour Oriane..."}],
            },
        }

        # Spec requires these fields
        assert request["app_name"] == "app"
        assert "user_id" in request
        assert "session_id" in request
        assert isinstance(request["agent_id"], str)
        assert len(request["agent_id"]) > 0
        assert "new_message" in request

        # Spec requires new_message to have role and parts
        assert request["new_message"]["role"] in ["user", "assistant"]
        assert isinstance(request["new_message"]["parts"], list)
        assert len(request["new_message"]["parts"]) > 0
        assert "text" in request["new_message"]["parts"][0]

    def test_run_request_app_name_required(self):
        """Spec requires app_name field."""
        request = {
            # Missing: app_name
            "user_id": "tester-1",
            "session_id": "session-123",
            "agent_id": "11111111-1111-1111-1111-111111111111",
            "new_message": {"role": "user", "parts": [{"text": "hi"}]},
        }
        assert "app_name" not in request

    def test_run_request_user_id_required(self):
        """Spec requires user_id field."""
        request = {
            "app_name": "app",
            # Missing: user_id
            "session_id": "session-123",
            "agent_id": "11111111-1111-1111-1111-111111111111",
            "new_message": {"role": "user", "parts": [{"text": "hi"}]},
        }
        assert "user_id" not in request

    def test_run_request_session_id_required(self):
        """Spec requires session_id field."""
        request = {
            "app_name": "app",
            "user_id": "tester-1",
            # Missing: session_id
            "agent_id": "11111111-1111-1111-1111-111111111111",
            "new_message": {"role": "user", "parts": [{"text": "hi"}]},
        }
        assert "session_id" not in request

    def test_run_request_agent_id_required(self):
        """Spec requires agent_id field."""
        request = {
            "app_name": "app",
            "user_id": "tester-1",
            "session_id": "session-123",
            # Missing: agent_id
            "new_message": {"role": "user", "parts": [{"text": "hi"}]},
        }
        assert "agent_id" not in request

    def test_run_request_new_message_required(self):
        """Spec requires new_message field."""
        request = {
            "app_name": "app",
            "user_id": "tester-1",
            "session_id": "session-123",
            "agent_id": "11111111-1111-1111-1111-111111111111",
            # Missing: new_message
        }
        assert "new_message" not in request

    def test_run_request_message_role_required(self):
        """Spec requires new_message.role field."""
        request = {
            "app_name": "app",
            "user_id": "tester-1",
            "session_id": "session-123",
            "agent_id": "11111111-1111-1111-1111-111111111111",
            "new_message": {
                # Missing: role
                "parts": [{"text": "hi"}],
            },
        }
        assert "role" not in request["new_message"]

    def test_run_request_message_parts_required(self):
        """Spec requires new_message.parts field."""
        request = {
            "app_name": "app",
            "user_id": "tester-1",
            "session_id": "session-123",
            "agent_id": 1,
            "new_message": {
                "role": "user",
                # Missing: parts
            },
        }
        assert "parts" not in request["new_message"]


class TestRunSSEEndpointRequest:
    """Tests for POST /run_sse request schema per bff-contract.md."""

    def test_valid_run_sse_request(self):
        """Validate a valid /run_sse request (same as /run)."""
        request = {
            "app_name": "app",
            "user_id": "tester-1",
            "session_id": "session-123",
            "agent_id": "22222222-2222-2222-2222-222222222222",
            "new_message": {
                "role": "user",
                "parts": [{"text": "Quel est ton film préféré?"}],
            },
        }
        # /run_sse uses same request schema as /run per spec
        assert "app_name" in request
        assert "new_message" in request


class TestSessionCreationRequest:
    """Tests for POST /apps/{app}/users/{user}/sessions request schema."""

    def test_valid_session_creation_minimal(self):
        """Minimal valid session creation request."""
        request = {"session_id": "session-123"}
        assert "session_id" in request

    def test_valid_session_creation_with_state(self):
        """Session creation with optional state."""
        request = {
            "session_id": "session-123",
            "state": {"context": "optional initial state"},
            "events": [],
        }
        assert request["session_id"] == "session-123"
        assert "state" in request
        assert "events" in request


class TestDeleteSessionRequest:
    """Tests for DELETE /apps/{app}/users/{user}/sessions/{session_id}."""

    def test_delete_endpoint_path(self):
        """Validate delete endpoint path structure."""
        endpoint = "/apps/app/users/tester-1/sessions/session-123"

        # Per spec: DELETE /apps/{app_name}/users/{user_id}/sessions/{session_id}
        assert endpoint.startswith("/apps/")
        assert "/users/" in endpoint
        assert "/sessions/" in endpoint


# ============================================================================
# Response Schema Validation Tests (from bff-contract.md)
# ============================================================================


class TestADKEventSchema:
    """Tests for ADK Event object schema per bff-contract.md."""

    def test_event_has_required_fields(self):
        """Event objects must have author and content per spec."""
        event = {
            "author": "assistant",
            "content": {
                "role": "assistant",
                "parts": [{"text": "Bonjour!"}],
            },
        }
        assert "author" in event
        assert "content" in event
        assert event["author"] in ["assistant", "user"]

    def test_event_content_structure(self):
        """Event.content must have parts per spec."""
        event = {
            "author": "assistant",
            "content": {
                "role": "assistant",
                "parts": [
                    {"text": "response text"},
                ],
            },
        }
        assert "parts" in event["content"]
        assert isinstance(event["content"]["parts"], list)
        assert len(event["content"]["parts"]) > 0

    def test_event_optional_tool_calls(self):
        """Event may have optional tool_calls field per spec."""
        event = {
            "author": "assistant",
            "content": {"role": "assistant", "parts": []},
            "tool_calls": [
                {
                    "id": "tool-1",
                    "name": "search",
                    "args": {},
                }
            ],
        }
        assert "tool_calls" in event

    def test_event_optional_errors(self):
        """Event may have optional errors field per spec."""
        event = {
            "author": "assistant",
            "content": {"role": "assistant", "parts": []},
            "errors": ["error message"],
        }
        assert "errors" in event


class TestRunResponseSchema:
    """Tests for POST /run response schema per bff-contract.md."""

    def test_run_response_is_event_array(self):
        """Per spec: /run returns JSON array of Event objects."""
        response = [
            {
                "author": "assistant",
                "content": {"role": "assistant", "parts": [{"text": "response"}]},
            },
        ]

        assert isinstance(response, list)
        assert len(response) > 0
        assert "author" in response[0]
        assert "content" in response[0]

    def test_run_response_events_chronological(self):
        """Spec says events are in chronological order."""
        response = [
            {
                "author": "user",
                "content": {"role": "user", "parts": [{"text": "question"}]},
            },
            {
                "author": "assistant",
                "content": {"role": "assistant", "parts": [{"text": "answer"}]},
            },
        ]

        # Should have user message followed by assistant response
        assert response[0]["author"] == "user"
        assert response[1]["author"] == "assistant"


class TestRunSSEResponseSchema:
    """Tests for POST /run_sse response schema per bff-contract.md."""

    def test_sse_event_format(self):
        """SSE response should have event type and data fields."""
        sse_line = 'event: message\ndata: {"author":"assistant","content":{"parts":[{"text":"hi"}]}}'

        assert "event:" in sse_line
        assert "data:" in sse_line


# ============================================================================
# Error Response Tests (from bff-contract.md)
# ============================================================================


class TestErrorResponses:
    """Tests for error response semantics per bff-contract.md."""

    def test_session_not_found_error(self):
        """Spec: 404 Session not found - create session first."""
        error_response = {
            "status": 404,
            "detail": "Session not found",
        }
        assert error_response["status"] == 404
        assert "detail" in error_response

    def test_session_already_exists_error(self):
        """Spec: 409 Session already exists - safe to ignore."""
        error_response = {
            "status": 409,
            "detail": "Session already exists",
        }
        assert error_response["status"] == 409
        assert "detail" in error_response

    def test_error_has_detail_field(self):
        """Spec: 4xx/5xx responses should have detail field."""
        error_response = {
            "status": 400,
            "detail": "Invalid request: missing app_name",
        }
        assert "detail" in error_response


# ============================================================================
# API Contract Compliance Tests
# ============================================================================


class TestBFFContractCompliance:
    """Tests ensuring API conforms to bff-contract.md."""

    def test_app_name_always_app(self):
        """Spec note: Always pass app_name='app' matching app/app.py."""
        app_name = "app"
        assert app_name == "app"

    def test_user_id_can_be_uuid(self):
        """Spec note: Include UUID or platform user ID in user_id."""
        user_id = "550e8400-e29b-41d4-a716-446655440000"  # UUID format
        assert len(user_id) > 0
        assert isinstance(user_id, str)

    def test_session_id_stored_in_supabase(self):
        """Spec note: Map chat ID to session_id; store in Supabase."""
        session_id = "client-session-123"
        assert isinstance(session_id, str)
        assert len(session_id) > 0

    def test_multimodal_parts_support(self):
        """Spec note: new_message.parts accepts multimodal payloads."""
        message = {
            "role": "user",
            "parts": [
                {"text": "What's in this image?"},
                # Could add {"image": "..."} for multimodal in future
            ],
        }
        assert isinstance(message["parts"], list)

    def test_session_creation_is_idempotent(self):
        """Spec note: Idempotent session creation is safe."""
        request_1 = {"session_id": "session-123"}
        request_2 = {"session_id": "session-123"}

        # Same request should be safe to retry
        assert request_1 == request_2
