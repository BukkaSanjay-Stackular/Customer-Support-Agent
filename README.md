# Autonomous Customer Support Agent System

Production-oriented multi-agent customer support system using LangGraph for orchestration, FastAPI for the backend API, and Streamlit for a simple UI.

## Features
- Intent classification (Gemini)
- RAG retrieval (FAISS + sentence-transformers) with **separate indexes** per intent
- Tool calling via mock data stored in a single Excel workbook (multiple sheets)
- Conversation memory persisted to SQLite
- Escalation based on confidence threshold and failures
- Graph visualization exported to `graph_visualization.png`

## Quickstart

### 1) Create a Python env and install deps
```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### 2) Configure environment
Copy `.env.example` to `.env` in the project root (recommended), or create a `.env` manually:
```env
GOOGLE_API_KEY=your_key_here
LLM_PROVIDER=auto
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=
APP_ENV=dev
LOG_LEVEL=INFO
CONFIDENCE_ESCALATION_THRESHOLD=0.6
CORS_ALLOW_ORIGINS=http://localhost:8501,http://127.0.0.1:8501
DATA_DIR=./data
EXCEL_WORKBOOK_PATH=./data/mock_support_data.xlsx
SQLITE_PATH=./data/support.db
DOCS_DIR=./data/docs
FAISS_DIR=./data/faiss

# Optional: bigger mock dataset
MOCK_ORDERS_COUNT=200
MOCK_REFUNDS_COUNT=120
MOCK_USERS_COUNT=250
```

LLM provider notes:
- `LLM_PROVIDER=auto` uses Gemini if `GOOGLE_API_KEY` is set, otherwise uses Ollama.
- For Ollama, set `OLLAMA_MODEL` to one of your locally available models (for example `llama3.1`).

### 3) Generate mock data and build FAISS indexes
```bash
python -m app.rag.ingest
```

### 4) Generate graph visualization
```bash
python -m app.graph.visualize
```

### 5) Run backend
```bash
python -m uvicorn app.main:app --reload
```

Windows PowerShell shortcut:
```powershell
./scripts/run_backend.ps1
```

### 6) Run frontend
```bash
python -m streamlit run frontend/streamlit_app.py
```

Windows PowerShell shortcut:
```powershell
./scripts/run_frontend.ps1
```

## API
- `POST /chat` — main chat endpoint

## Notes
- Tool lookups are **exact match only** on `order_id` / `user_id`.
- Separate FAISS indexes are built under `data/faiss/<index_name>/`.

## Tracing (LangSmith)
To trace the agent flow (LangGraph nodes) and tool usage:

1) Set these in `.env`:
```env
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=...
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_PROJECT=CustomerSupportAgent
```

2) Restart the backend.

Implementation note: the app auto-loads `.env` and mirrors `LANGSMITH_*` to the `LANGCHAIN_*` variables used by LangChain/LangGraph.
