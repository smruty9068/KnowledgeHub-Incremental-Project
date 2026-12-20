"""Integration test for FastAPI RAG endpoints."""

from pathlib import Path

from fastapi.testclient import TestClient

from knowledgehub.api.dependencies import get_knowledge_service
from knowledgehub.api.main import app
from knowledgehub.ingestion.indexer import ChromaIndexer
from knowledgehub.services.knowledge_service import KnowledgeService


def test_rag_api_health_ingest_and_ask(tmp_path: Path):
    indexer = ChromaIndexer(persist_directory=tmp_path, collection_name="test_api")
    app.dependency_overrides[get_knowledge_service] = lambda: KnowledgeService(indexer=indexer)
    try:
        client = TestClient(app)
        assert client.get("/health").json() == {"status": "ok"}

        ingest_resp = client.post("/documents/ingest")
        assert ingest_resp.status_code == 200
        assert ingest_resp.json()["files_loaded"] >= 19

        ask_resp = client.post(
            "/knowledge/ask",
            json={"question": "What is the deductible under POL-001?", "session_id": "api-s1", "role": "public"},
        )
        assert ask_resp.status_code == 200
        assert ask_resp.json()["sufficient_context"] is True

        bad_filter = client.post("/knowledge/ask", json={"question": "test", "role": "unknown_role"})
        assert bad_filter.status_code == 400
    finally:
        app.dependency_overrides.clear()
