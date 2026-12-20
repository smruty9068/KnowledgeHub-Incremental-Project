# KnowledgeHub — Project Flow & Architecture (`format.md`)

## 1. Overview
KnowledgeHub is a simple, modular Insurance Claims & Knowledge Assistant built with **FastAPI**, **LangChain**, **ChromaDB**, **Gemini**, and **LangGraph**.

## 2. How to Run
```powershell
$env:PYTHONPATH="src"; uvicorn knowledgehub.api.main:app --reload
```
Open Swagger UI at: `http://127.0.0.1:8000/docs`

## 3. End-to-End Flow

### A. Document Ingestion & RAG (`/documents/ingest`, `/knowledge/ask`)
1. `POST /documents/ingest` loads `.txt` / `.pdf` files from `data/raw/` (`policies/`, `sops/`, `historical_claims/`).
2. Documents are cleaned, metadata-normalised, split with `RecursiveCharacterTextSplitter`, embedded with `models/gemini-embedding-001`, and persisted in `storage/chroma_db/`.
3. `POST /knowledge/ask` runs hybrid retrieval (Chroma dense + BM25 + RRF) and generates a grounded answer with citations using `gemini-3.5-flash-lite`.

### B. Conversational `/knowledge/chat` with Tools & Session Memory
1. `POST /knowledge/chat` accepts `question` and `session_id`.
2. `ConversationMemory` (`src/knowledgehub/memory/conversation.py`) fetches all previous turns for that `session_id` in memory.
3. `GeminiToolAgent` (`src/knowledgehub/agents/gemini_tool_agent.py`) binds business tools (`get_claim_details`, `lookup_policy_coverage`, `calculate_repair_estimate`, `search_knowledge`) and executes tool calls when needed (e.g. repair estimate questions).

### C. LangGraph Claim Processing with Human-in-the-Loop (`/claims/{claim_id}/process`, `/claims/{claim_id}/approve`)
1. `POST /claims/{claim_id}/process` starts the LangGraph `StateGraph` (`src/knowledgehub/workflows/claim_graph.py`):
   - `load_claim` → loads the claim from `data/synthetic_db/claims.json`
   - `policy_check` → checks policy coverage in `data/synthetic_db/policies.json`
   - `human_approval` → pauses execution using LangGraph `interrupt(...)`
2. `POST /claims/{claim_id}/approve` resumes the paused graph via `Command(resume=decision)`:
   - `update_claim` → updates `claim_status` (`approved` / `rejected`) in `data/synthetic_db/claims.json`.
