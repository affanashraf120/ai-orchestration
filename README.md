# AI Orchestration Backend

A local-first AI orchestration backend that streams assistant replies over SSE, uses a multi-agent pipeline (Planner → Worker → Critic → Synthesizer), implements tool-calling to MongoDB for reads/writes, manages context-aware engagement with session memory across multi-turn conversations, and persists conversation data for analytics.

## Features

- **Multi-Agent Orchestration**: 4-agent pipeline (Planner, Worker, Critic, Synthesizer)
- **Streaming Responses**: Real-time token-by-token streaming via SSE
- **Context-Aware Memory**: Short-term memory (last K turns) + long-term summaries
- **Database Tool Calling**: MongoDB operations (find, insert, aggregate) with logging
- **Session Management**: Multi-user, multi-session conversation tracking
- **Observability**: Metrics, vitals, and health endpoints
- **OpenRouter Integration**: Uses OpenRouter for LLM provider abstraction

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Application                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐     │
│  │  Chat    │  │ Sessions │  │ Metrics  │  │  Health  │     │
│  │ Router   │  │ Router   │  │ Router   │  │ Router   │     │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘     │
└───────┼─────────────┼──────────────┼──────────────┼─────────┘
        │             │              │              │
        └─────────────┴──────────────┴──────────────┘
                      │
        ┌─────────────▼──────────────┐
        │   Orchestration Graph      │
        │  ┌──────┐   ┌──────┐       │
        │  │Planner│→ │Worker│       │
        │  └──────┘   └───┬──┘       │
        │                │           │
        │            ┌───▼───┐       │
        │            │ Critic│       │
        │            └───┬───┘       │
        │                │           │
        │            ┌───▼────────┐  │
        │            │Synthesizer │  │
        │            └────────────┘  │
        └─────────────┬──────────────┘
                      │
        ┌─────────────┴──────────────┐
        │                            │
┌───────▼────────┐        ┌─────────▼────────┐
│  Memory        │        │  Tools           │
│  Manager       │        │  ┌─────────────┐ │
│  ┌──────────┐  │        │  │ db.find     │ │
│  │ Context  │  │        │  │ db.insert   │ │
│  │ Packing  │  │        │  │ db.aggregate│ │
│  └──────────┘  │        │  └─────────────┘ │
│  ┌──────────┐  │        └──────────────────┘
│  │Summarizer│  │
│  └──────────┘  │
└───────┬────────┘
        │
┌───────▼────────────────────────────┐
│      MongoDB                       │
│  ┌──────────┐  ┌──────────┐        │
│  │ messages │  │ sessions │        │
│  └──────────┘  └──────────┘        │
│  ┌──────────┐  ┌──────────┐        │
│  │tool_calls│  │suggestions│       │
│  └──────────┘  └──────────┘        │
└────────────────────────────────────┘
        │
┌───────▼────────┐
│  OpenRouter    │
│  LLM Provider  │
└────────────────┘
```

## Setup

### Prerequisites

- Python 3.11+
- MongoDB 6.0+
- Docker & Docker Compose (optional)

### Local Setup

1. **Clone and install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up environment variables:**
   Copy the example environment file and update with your values:
   ```bash
   cp .env.example .env
   ```
   
   Then edit `.env` and set your OpenRouter API key:
   ```bash
   OPENROUTER_API_KEY=your_actual_api_key_here
   ```
   
   **Note:** `API_KEY` is also supported as a fallback for backward compatibility, but `OPENROUTER_API_KEY` is preferred.

3. **Start MongoDB:**
   ```bash
   # Using Docker
   docker run -d -p 27017:27017 mongo:6.0
   
   # Or use your local MongoDB instance
   ```

4. **Create database indexes:**
   ```bash
   python -c "import asyncio; from src.db.indexes import create_indexes; asyncio.run(create_indexes())"
   ```

5. **Seed sample data (optional):**
   ```bash
   python scripts/seed.py
   ```

6. **Run the application:**
   ```bash
   uvicorn src.api.main:app --reload
   ```

### Docker Setup

1. **Create `.env` file:**
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` and set your OpenRouter API key (see above)

2. **Build and start:**
   ```bash
   docker-compose up --build
   ```

3. **Create indexes:**
   ```bash
   docker-compose exec app python -c "import asyncio; from src.db.indexes import create_indexes; asyncio.run(create_indexes())"
   ```

4. **Seed data (optional):**
   ```bash
   docker-compose exec app python scripts/seed.py
   ```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENROUTER_API_KEY` | OpenRouter API key (required, preferred) | - |
| `API_KEY` | OpenRouter API key (fallback for backward compatibility) | - |
| `OPENROUTER_MODEL` | LLM model to use | `anthropic/claude-3.5-sonnet` |
| `OPENROUTER_SITE_URL` | Site URL for OpenRouter | `http://localhost` |
| `OPENROUTER_APP_NAME` | App name for OpenRouter | `AI Orchestration Backend` |
| `MONGO_URI` | MongoDB connection string | `mongodb://localhost:27017` |
| `DEV_KEY` | Development API key | `devkey` |

## Authentication

The API uses a simple development authentication scheme:
- **Header**: `Authorization: Bearer devkey`
- **Purpose**: Basic API protection for development
- **Note**: For production, replace with proper JWT/OAuth authentication

**User Management**: 
- Users are identified by `userId` (client-provided identifier)
- Users and sessions are created automatically when a chat stream starts
- No explicit user registration required

## API Endpoints

### Chat Streaming

```bash
curl -N -X POST http://localhost:8000/v1/chat/stream \
  -H "Authorization: Bearer devkey" \
  -H "Content-Type: application/json" \
  -d '{
    "sessionId": "s1",
    "userId": "user_1",
    "prompt": "Summarize our last discussion and propose next steps.",
    "short_term_k": 6
  }'
```

**SSE Events:**
- `agent`: Agent name change
- `token`: Text token from streaming response
- `tool_call_started`: Tool invocation started
- `tool_call_completed`: Tool invocation completed
- `done`: Final response with fullText, suggestions, and timings

### Sessions

```bash
# Get session
curl http://localhost:8000/v1/sessions/s1 \
  -H "Authorization: Bearer devkey"

# List sessions for a specific user
curl "http://localhost:8000/v1/sessions?userId=user_1" \
  -H "Authorization: Bearer devkey"

# List all sessions (dev mode - userId is optional)
curl "http://localhost:8000/v1/sessions" \
  -H "Authorization: Bearer devkey"
```

### Suggestions

```bash
curl http://localhost:8000/v1/suggestions/s1 \
  -H "Authorization: Bearer devkey"
```

### Metrics

```bash
curl http://localhost:8000/v1/metrics/s1 \
  -H "Authorization: Bearer devkey"
```

### Vitals

```bash
curl http://localhost:8000/v1/vitals
```

### Health

```bash
curl http://localhost:8000/v1/health
```

## Context Packing Strategy

The context manager packs conversation context using the following strategy:

```
Context = [
  System Metadata,
  Session Summary (if exists and history > budget),
  Last K User/Assistant Turns,
  Current User Prompt
]
```

**Token Budgeting:**
- Token estimate: `tokens = ceil(len(chars) / 4)`
- Default budget: 200 tokens
- When history exceeds budget, a summary is generated using the LLM
- Summary replaces older history while preserving key information

**Packing Order:**
1. System metadata (app name, version)
2. Running summary (if available)
3. Last K turns (default: 6, configurable via `short_term_k`)
4. Current user prompt

## Metrics Formulas

### TTFT (Time To First Token)
```
TTFT = firstTokenAt - requestStart
```

### Total Time
```
Total = completedAt - requestStart
```

### Token Estimate
```
tokens = ceil(len(chars) / 4)
```

## Multi-Agent Pipeline

### Planner
- Expands user prompt into 1-3 sub-tasks
- Creates data access plan
- Considers conversation history and summary
- Streams plan generation

### Worker
- Executes sub-tasks
- Calls DB tools (find, insert, aggregate) when needed
- Returns structured findings
- All tool calls are logged to `tool_calls` collection

### Critic
- Sanity-checks Worker output
- If confidence is low, requests one retry (single recovery loop max)
- Prevents infinite retry loops

### Synthesizer
- Produces final text answer with streaming
- Generates exactly 3 follow-up suggestions
- Uses context (summary + recent turns + findings)

## Database Schema

### Collections

**messages**
- `sessionId`, `userId`, `role`, `text`, `ts`
- `toolCalls`, `plan`, `critic`, `suggestions`, `timings`

**sessions**
- `sessionId`, `userId`, `running_summary`, `createdAt`, `updatedAt`

**tool_calls**
- `sessionId`, `userId`, `tool`, `args`, `ok`, `latencyMs`, `result`, `collection`, `ts`

## Project Structure

```
src/
  api/
    main.py              # FastAPI app
    models.py            # Pydantic models
    routers/
      chat.py           # Chat streaming endpoint
      sessions.py        # Session management
      suggestions.py     # Suggestions retrieval
      metrics.py         # Metrics endpoint
      vitals.py          # System vitals
      health.py          # Health check
  orchestration/
    graph.py            # Main orchestration pipeline
    agents/
      planner.py        # Planning agent
      worker.py         # Execution agent
      critic.py         # Quality control agent
      synthesizer.py    # Response generation agent
    tools/
      db_tools.py       # Database tool operations
  memory/
    context_manager.py  # Context packing & summarization
  llm/
    openrouter_client.py # OpenRouter LLM client
  db/
    client.py           # MongoDB client
    models.py            # Database models
    indexes.py           # Index creation
scripts/
  seed.py               # Database seeding script
```

## Testing

```bash
# Test streaming endpoint
curl -N -X POST http://localhost:8000/v1/chat/stream \
  -H "Authorization: Bearer devkey" \
  -H "Content-Type: application/json" \
  -d '{"sessionId": "test1", "userId": "user1", "prompt": "Hello"}'

# Test health
curl http://localhost:8000/v1/health

# Test vitals
curl http://localhost:8000/v1/vitals
```
