# AI Agents Lab - RAG + LangChain Agent

A Python AI-agent web app: **FastAPI** backend, **LangChain** orchestration, **ChromaDB** vector store,
**Ollama** (`qwen2.5:3b`) for both chat and embeddings, and a **React + Vite** light-glassmorphism UI.

## Features

- Full RAG pipeline: upload (UI) or local folder -> chunking -> embeddings (`nomic-embed-text`) -> ChromaDB -> grounded answers with citations
- Agentic patterns: conditional **routing**, **tool calling**, **reflection** (self-check + revise)
- Conversation memory (sliding window per session) and query rewriting for follow-ups
- Structured outputs (Pydantic) for routing and reflection
- Local-only inference through Ollama; no cloud API key or external LLM service required
- Agent trace view showing every step of the last run

## Project structure

```
ai-agent-lab/
  README.md
  backend/
    requirements.txt
    .env.example
    data/docs/            <- local folder ingestion (sample file included)
    app/
      main.py             <- FastAPI routes
      config.py           <- settings from .env
      services/
        llm.py            <- Ollama chat model + embeddings
        rag.py            <- load, chunk, embed, index, retrieve
        agent.py          <- router, RAG chain, reflection, tool loop
        tools.py          <- calculator, current_time, list_documents
        memory.py         <- conversation memory
        prompts.py        <- context engineering (all system prompts)
        schemas.py        <- structured outputs + API models
  frontend/               <- React + Vite UI
```

## Setup

### 1. Ollama models

```bash
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
ollama serve
```

### 2. Backend (Python 3.10+)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

The project uses Ollama only. No Gemini or Google API key is required.

### 3. Frontend (Node 18+)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The Vite dev server proxies `/api` to the backend on port 8000.

### 4. Try it

1. Click **Index local folder** to load the sample document, or upload your own PDF/TXT/MD.
2. Ask: "What are the agentic design patterns?" (RAG route)
3. Ask: "Calculate (125 * 4) / 5" (tool route)
4. Ask: "Hi!" (chat route)
5. Open **Agent Trace** to see routing, retrieval and reflection steps.

## Architecture walkthrough (for the demo)

**RAG pipeline** (`services/rag.py`)
1. Load files with `PyPDFLoader` / `TextLoader`.
2. Split with `RecursiveCharacterTextSplitter` (800 chars, 120 overlap).
3. Embed with Ollama `nomic-embed-text`, store in a persistent ChromaDB collection.
4. At query time: similarity search (top-k = 4) and format numbered context blocks.

**LangChain orchestration** (`services/agent.py`)
- Chains built with `ChatPromptTemplate | llm | StrOutputParser` (runnables).
- `with_structured_output(Pydantic)` for the router and the reflection step.
- `MessagesPlaceholder` injects conversation memory; a rewrite chain makes follow-up questions standalone.

**Agentic pattern: routing + tool calling + reflection**
1. Router (structured output) picks `rag`, `tools` or `chat`.
2. RAG branch: rewrite -> retrieve -> grounded draft -> **reflection** (is it grounded and complete?) -> if not, re-retrieve with an improved query and revise.
3. Tools branch: `bind_tools` loop with `calculator`, `current_time`, `list_documents`.
4. Chat branch: plain answer.

**Context engineering** (`services/prompts.py`): strict grounding rules, citation format, language matching, and a bounded memory window.

**Error handling**: Ollama connection failures return a clear hint; structured-output failures fall back to safe defaults.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | status and model config |
| POST | `/api/chat` | run the agent |
| DELETE | `/api/chat/{session_id}` | clear memory |
| GET | `/api/documents` | list indexed files |
| POST | `/api/documents/upload` | upload and index a file |
| POST | `/api/documents/ingest-folder` | index `backend/data/docs` |
| DELETE | `/api/documents/{name}` | remove a file |
