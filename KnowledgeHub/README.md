# KnowledgeHub

Incremental nine-day insurance claims and knowledge assistant project built with Python, FastAPI, ChromaDB, Gemini, LangGraph, and MCP.

## Project Structure

- `data/` — Raw policy/SOP/historical claim documents, synthetic JSON fixtures, evaluation sets, and agent scenarios.
- `storage/` — Local ChromaDB vector store, cache, LangGraph checkpoints, and SQLite database (gitignored).
- `notebooks/` — Incremental experiment notebooks for document loading, chunking, embeddings, hybrid RAG, reranking, and memory/caching.
- `src/knowledgehub/` — Core application package (config, schemas, ingestion, retrieval, RAG, tools, agents, workflows, memory, cache, MCP, services, repositories, observability, API).
- `tests/` — Unit, integration, and evaluation suites.
- `scripts/` — CLI utilities for seeding the synthetic database and building/rebuilding the Chroma index.

## Getting Started

1. Copy `.env.example` to `.env` and set `GEMINI_API_KEY`.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run tests:
   ```bash
   pytest
   ```
