# Reusable Analytics Chatbot Platform

This project is a reusable analytics chatbot foundation. `attendance` is the
first implemented domain, selected with `DOMAIN=attendance`.

## Structure

```text
app/                 FastAPI endpoints
app/graph/           LangGraph chat routing workflow
core/                reusable config, db, pipeline, chat router, LLM service
domains/attendance/ attendance schema, transform, queries, and intents
llm/                 local Ollama client and prompt builders
rag/                 ChromaDB RAG over safe aggregated summaries
orchestration/       Prefect data refresh flow
frontend/            React/Vite browser chat UI
data/                sample source data
tests/               regression tests
```

Archived Airflow, Superset, BI, older local AI experiments, and RAG files are
preserved in `_archive/` and are not required by the active app.

## Start

```bash
cp .env.example .env
docker compose up -d --build
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

Chat UI:

```text
http://localhost:5173
```

Run the active domain pipeline:

```bash
docker compose exec api python -m core.pipeline
```

## Phase 3: Local LLM Answers

Phase 3 adds optional local Ollama answer rewriting. PostgreSQL and predefined
SQL queries remain the source of truth. Ollama only receives safe aggregated
query results, not raw attendance rows.

Pull the default local model:

```bash
docker compose exec ollama ollama pull llama3.2:1b
docker compose exec ollama ollama pull nomic-embed-text
```

Enable or disable LLM rewriting in `.env`:

```env
USE_LLM=true
OLLAMA_HOST=http://ollama:11434
OLLAMA_MODEL=llama3.2:1b
```

For local Ollama outside Docker:

```env
OLLAMA_HOST=http://localhost:11434
```

If Ollama is unavailable or the model is missing, `/chat` returns the
deterministic SQL-backed answer with `llm_used: false`.

## Phase 4: RAG Over Aggregated Summaries

Phase 4 adds ChromaDB retrieval over safe attendance summaries. RAG is used for
broader questions such as trends, overviews, monthly comparisons, and anomalies.
Exact numeric questions still use predefined SQL.

Privacy rule: ChromaDB stores only aggregated summaries. It must not store raw
student-level rows, names, IDs, emails, phone numbers, addresses, or individual
records.

RAG configuration:

```env
USE_RAG=true
CHROMA_HOST=chroma
CHROMA_PORT=8000
CHROMA_COLLECTION=attendance_summaries
OLLAMA_EMBED_MODEL=nomic-embed-text
```

Rebuild the RAG index:

```bash
curl -X POST http://127.0.0.1:8000/rag/rebuild \
  -H "Content-Type: application/json"
```

Check RAG status:

```bash
curl http://127.0.0.1:8000/rag/status
```

## Phase 5: LangGraph Chat Routing

Phase 5 adds a LangGraph workflow around the chatbot. The graph chooses one of
three routes:

- `sql` for exact attendance facts, counts, totals, dates, grades, programs, or timings
- `rag` for broader summaries, explanations, project context, or report-style questions
- `fallback` for unclear or unsupported questions

The graph does not duplicate SQL or RAG business logic. It delegates to the
existing reusable modules and returns a `route` field in `/chat` responses.

## Phase 6: Prefect Data Orchestration

Phase 6 adds Prefect for backend data refresh orchestration. Prefect is separate
from LangGraph: LangGraph routes chat questions, while Prefect refreshes data.

The Prefect flow:

```text
ETL -> PostgreSQL validation -> RAG rebuild -> RAG validation -> API health
```

Manual run from the host:

```bash
python -m orchestration.flows
```

Manual run in Docker:

```bash
docker compose exec -e PREFECT_API_URL=http://prefect-server:4200/api api python -m orchestration.flows
```

Prefect UI:

```text
http://localhost:4200
```

Optional deployment helper:

```bash
python -m orchestration.deploy
```

Scheduling is optional for this phase. A daily 8 AM or weekly Monday schedule
can be attached later without changing the chatbot.

## Phase 7: Chat UI

Phase 7 adds a React/Vite browser interface for the existing FastAPI chatbot.
The UI calls the current `/health` and `/chat` endpoints and does not change
LangGraph, SQL, RAG, Ollama, ETL, or Prefect behavior.

Frontend URL:

```text
http://localhost:5173
```

Backend URL:

```text
http://localhost:8000
```

Start everything:

```bash
docker compose up -d --build
```

Example UI questions:

- What is the total attendance?
- Which grade has the highest attendance?
- What is attendance by program?
- What was attendance on 2026-05-24?
- Summarize attendance trends.
- Give me an attendance overview.

If the UI shows the API as offline, check the backend:

```bash
docker compose ps
curl http://127.0.0.1:8000/health
```

The backend allows local browser calls from `http://localhost:5173` and
`http://127.0.0.1:5173` only.

## Chat Examples

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"What is the total attendance?"}'
```

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Which grade has the highest attendance?"}'
```

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"What is attendance by program?"}'
```

Supported intents:

- `total_attendance`
- `record_count`
- `date_range`
- `attendance_by_grade`
- `top_grade`
- `attendance_by_program`
- `top_program`
- `attendance_by_timing`
- `attendance_by_date`
- `rag_summary`
- `trend_summary`
- `monthly_comparison`
- `anomaly_summary`

List supported intents:

```bash
curl http://127.0.0.1:8000/intents
```

RAG examples:

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Summarize attendance trends."}'
```

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Give me an attendance overview."}'
```

LangGraph route examples:

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"What is the total attendance?"}'
```

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"Explain what the ETL utility files do."}'
```

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"Tell me something random."}'
```

## Scope

Included: PostgreSQL, schema-per-domain storage, attendance transform,
deterministic SQL chatbot, FastAPI endpoints, Docker-first local development,
optional local Ollama response rewriting, and ChromaDB RAG over aggregated
attendance summaries, LangGraph chatbot routing, and Prefect data orchestration.

Not included yet: Airflow, Superset, external LLM APIs, or advanced agents.
