# BFF Integration Guide

This guide shows how to integrate the ADK agent service with your Next.js Backend-For-Frontend (BFF) application.

## Overview

The ADK agent service exposes REST and SSE endpoints that your BFF can call to interact with the Oriane interview agent. The typical flow is:

```
Browser → Next.js BFF → ADK Agent Service → Gemini API
```

## Prerequisites

- ADK agent service running (see [README.md](../README.md))
- Next.js 13+ or similar backend framework
- TypeScript (recommended)
- The ADK service is accessible at `http://localhost:8000` (or your configured host/port)

## CORS Setup

### For Local Development

Set the `BFF_ORIGINS` environment variable in `.env.local`:

```bash
# .env.local
BFF_ORIGINS=http://localhost:3000
```

Then run the ADK service using the CORS-enabled runner:

```bash
# Terminal 1: Start ADK with CORS
python scripts/run_with_cors.py

# Or use the standard dev script (CORS disabled)
./scripts/dev.sh
```

### For Production

Use a reverse proxy (nginx, Cloudflare, etc.) to handle CORS instead of configuring it in the ADK service.

## API Endpoints

### Create/Reset Session

Before interacting with the agent, create a session:

```
POST /apps/{app_name}/users/{user_id}/sessions
Content-Type: application/json

{
  "session_id": "optional-client-session-id"
}
```

**Response:**
```json
{
  "session_id": "returned-session-id",
  "user_id": "user-id",
  "created_at": "2025-11-21T00:00:00Z"
}
```

### Streaming Interaction (Recommended)

Send a message and receive streaming responses:

```
POST /run_sse
Content-Type: application/json

{
  "app_name": "app",
  "user_id": "user-123",
  "session_id": "session-123",
  "new_message": {
    "role": "user",
    "parts": [{"text": "Bonjour, comment ça va?"}]
  }
}
```

**Response:** Server-Sent Events stream with events:

```
event: message
data: {
  "author": "assistant",
  "content": {
    "role": "assistant",
    "parts": [{"text": "Bonjour! Ça va très bien, merci..."}]
  }
}

event: message
data: {...}

event: final_response
data: {
  "total_input_tokens": 150,
  "total_output_tokens": 85
}
```

### Batch Interaction (Alternative)

If you don't need streaming:

```
POST /run
Content-Type: application/json

{
  "app_name": "app",
  "user_id": "user-123",
  "session_id": "session-123",
  "new_message": {
    "role": "user",
    "parts": [{"text": "Question here?"}]
  }
}
```

**Response:** Array of events
```json
[
  {
    "author": "assistant",
    "content": {
      "role": "assistant",
      "parts": [{"text": "Answer..."}]
    }
  }
]
```

## TypeScript Client Examples

### HTTP Client for Streaming

```typescript
// lib/adk-client.ts

interface AdkMessage {
  role: "user" | "assistant";
  parts: Array<{ text: string }>;
}

interface AdkRequest {
  app_name: string;
  user_id: string;
  session_id: string;
  new_message: AdkMessage;
}

interface AdkEvent {
  event: string;
  data: unknown;
}

export class AdkStreamClient {
  private baseUrl: string;

  constructor(baseUrl = "http://localhost:8000") {
    this.baseUrl = baseUrl;
  }

  /**
   * Send a message and stream responses back
   */
  async *streamMessage(request: AdkRequest): AsyncGenerator<AdkEvent> {
    const response = await fetch(`${this.baseUrl}/run_sse`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      const error = await response.text();
      throw new Error(`ADK request failed: ${response.status} ${error}`);
    }

    if (!response.body) {
      throw new Error("Response body is empty");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");

        // Process complete lines
        for (let i = 0; i < lines.length - 1; i++) {
          const line = lines[i];
          if (line.startsWith("event: ")) {
            const eventType = line.slice(7);
            const dataLine = lines[++i];
            if (dataLine?.startsWith("data: ")) {
              const data = JSON.parse(dataLine.slice(6));
              yield { event: eventType, data };
            }
          }
        }

        // Keep incomplete line in buffer
        buffer = lines[lines.length - 1];
      }
    } finally {
      reader.releaseLock();
    }
  }

  /**
   * Create a session
   */
  async createSession(
    appName: string,
    userId: string
  ): Promise<{ session_id: string }> {
    const response = await fetch(
      `${this.baseUrl}/apps/${appName}/users/${userId}/sessions`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({}),
      }
    );

    if (!response.ok) {
      throw new Error(`Failed to create session: ${response.status}`);
    }

    return response.json();
  }

  /**
   * Delete a session
   */
  async deleteSession(
    appName: string,
    userId: string,
    sessionId: string
  ): Promise<void> {
    const response = await fetch(
      `${this.baseUrl}/apps/${appName}/users/${userId}/sessions/${sessionId}`,
      { method: "DELETE" }
    );

    if (!response.ok) {
      throw new Error(`Failed to delete session: ${response.status}`);
    }
  }
}
```

### Usage in Next.js API Route

```typescript
// app/api/chat/route.ts

import { AdkStreamClient } from "@/lib/adk-client";

const adkClient = new AdkStreamClient(process.env.ADK_BASE_URL);

export async function POST(req: Request) {
  try {
    const { message, userId, sessionId } = await req.json();

    // Validate inputs
    if (!message || !userId || !sessionId) {
      return Response.json(
        { error: "Missing required fields" },
        { status: 400 }
      );
    }

    // Create a streaming response
    const stream = new ReadableStream({
      async start(controller) {
        try {
          const generator = adkClient.streamMessage({
            app_name: "app",
            user_id: userId,
            session_id: sessionId,
            new_message: {
              role: "user",
              parts: [{ text: message }],
            },
          });

          for await (const event of generator) {
            if (event.event === "message") {
              // Stream message events to client
              const data = event.data as {
                author: string;
                content: { parts: Array<{ text: string }> };
              };
              if (data.author === "assistant") {
                const text = data.content.parts
                  .map((p) => p.text)
                  .join("");
                controller.enqueue(
                  `data: ${JSON.stringify({ type: "message", text })}\n\n`
                );
              }
            } else if (event.event === "final_response") {
              // Stream final response with metadata
              controller.enqueue(
                `data: ${JSON.stringify({ type: "done", ...event.data })}\n\n`
              );
            }
          }

          controller.close();
        } catch (error) {
          const message =
            error instanceof Error ? error.message : "Unknown error";
          controller.error(new Error(message));
        }
      },
    });

    return new Response(stream, {
      headers: {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
        Connection: "keep-alive",
      },
    });
  } catch (error) {
    console.error("Chat error:", error);
    return Response.json(
      { error: "Internal server error" },
      { status: 500 }
    );
  }
}
```

### Session Management in BFF

```typescript
// lib/session-manager.ts

import { Database } from "@supabase/supabase-js";
import { AdkStreamClient } from "./adk-client";

const adkClient = new AdkStreamClient(process.env.ADK_BASE_URL);

export class SessionManager {
  constructor(private db: Database) {}

  /**
   * Get or create ADK session for a user
   */
  async getOrCreateSession(
    userId: string,
    chatId: string
  ): Promise<{ adkSessionId: string }> {
    // Check if we already have a mapping
    const { data: existing } = await this.db
      .from("adk_sessions")
      .select("adk_session_id")
      .eq("user_id", userId)
      .eq("chat_id", chatId)
      .single();

    if (existing) {
      return { adkSessionId: existing.adk_session_id };
    }

    // Create new ADK session
    const { session_id: adkSessionId } =
      await adkClient.createSession("app", userId);

    // Store mapping in database
    await this.db.from("adk_sessions").insert({
      user_id: userId,
      chat_id: chatId,
      adk_session_id: adkSessionId,
      created_at: new Date().toISOString(),
    });

    return { adkSessionId };
  }

  /**
   * Save a message to the transcript
   */
  async saveMessage(
    userId: string,
    chatId: string,
    role: "user" | "assistant",
    content: string,
    tokens?: { input: number; output: number }
  ): Promise<void> {
    await this.db.from("messages").insert({
      user_id: userId,
      chat_id: chatId,
      role,
      content,
      input_tokens: tokens?.input,
      output_tokens: tokens?.output,
      created_at: new Date().toISOString(),
    });
  }

  /**
   * Get conversation history
   */
  async getHistory(userId: string, chatId: string) {
    const { data } = await this.db
      .from("messages")
      .select("*")
      .eq("user_id", userId)
      .eq("chat_id", chatId)
      .order("created_at", { ascending: true });

    return data || [];
  }
}
```

## Error Handling

The ADK service returns standard HTTP status codes:

| Status | Meaning | Action |
|--------|---------|--------|
| 200 | Success | Process response normally |
| 400 | Bad request | Check request format/required fields |
| 404 | Session not found | Call `/sessions` to create session first |
| 409 | Session exists | Ignore if using idempotent session creation |
| 422 | Validation error | Check request schema matches API contract |
| 500 | Server error | Log and retry, or check ADK logs |

### Example Error Handling

```typescript
async function sendMessage(message: string, sessionId: string) {
  try {
    const response = await adkClient.streamMessage({
      app_name: "app",
      user_id: userId,
      session_id: sessionId,
      new_message: {
        role: "user",
        parts: [{ text: message }],
      },
    });

    // Process response...
  } catch (error) {
    if (error instanceof Error) {
      if (error.message.includes("404")) {
        // Session doesn't exist - create it
        const { session_id } = await adkClient.createSession("app", userId);
        // Retry with new session...
      } else if (error.message.includes("422")) {
        // Invalid request format
        console.error("Invalid message format:", error);
      } else {
        // Generic error
        console.error("Failed to send message:", error);
      }
    }
  }
}
```

## Performance Considerations

1. **Streaming vs. Batch**: Use `/run_sse` for better UX (progressive streaming)
2. **Token Cost**: Monitor `input_tokens` and `output_tokens` in final response
3. **Session Reuse**: Keep sessions alive for multi-turn conversations
4. **Timeout**: ADK requests may take 10-30+ seconds depending on response length
5. **Caching**: Cache session metadata in Supabase, not in BFF memory

## Testing

### Test Session Creation

```bash
curl -X POST http://localhost:8000/apps/app/users/test-user/sessions \
  -H "Content-Type: application/json" \
  -d '{}'
```

### Test Message with Streaming

```bash
curl -X POST http://localhost:8000/run_sse \
  -H "Content-Type: application/json" \
  -d '{
    "app_name": "app",
    "user_id": "test-user",
    "session_id": "session-123",
    "new_message": {
      "role": "user",
      "parts": [{"text": "Bonjour!"}]
    }
  }'
```

### Test with BFF Running

```bash
# From your BFF Next.js app
curl -X POST http://localhost:3000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Bonjour!",
    "userId": "test-user",
    "sessionId": "session-123"
  }'
```

## Troubleshooting

### CORS Error

**Error:** `Access to XMLHttpRequest blocked by CORS policy`

**Solutions:**
1. Ensure `BFF_ORIGINS` is set and includes your BFF origin
2. Restart ADK service with `python scripts/run_with_cors.py`
3. For production, use a reverse proxy instead
4. Check browser console for exact origin being blocked

### Session Not Found

**Error:** `404 Session not found`

**Solution:** Call `POST /apps/{app}/users/{user}/sessions` first to create a session

### Invalid Request

**Error:** `422 Validation error`

**Check:**
- All required fields present: `app_name`, `user_id`, `session_id`, `new_message`
- Message format: `{role: "user", parts: [{text: "..."}]}`
- No additional fields that ADK doesn't recognize

### Slow Responses

The ADK service calls Gemini API which can take 10-30 seconds. To debug:

1. Check ADK logs: `tail -f logs/dev.log`
2. Monitor Gemini API quota in Google Cloud Console
3. Consider caching common responses
4. Set reasonable client-side timeouts (60+ seconds)

## Next Steps

- Add authentication/authorization between BFF and ADK service
- Implement conversation analytics and metrics
- Add support for multimodal input (images, files)
- Create database schema for persistent transcripts
- Set up monitoring and error tracking

See [specs.md](./specs.md) for architecture details and [README.md](../README.md) for local development setup.
