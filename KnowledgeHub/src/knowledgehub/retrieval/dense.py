"""Dense vector retrieval over ChromaDB."""

from typing import Any

from knowledgehub.ingestion.indexer import ChromaIndexer
from knowledgehub.retrieval.filters import build_chroma_where
from knowledgehub.schemas.documents import RetrievalResult


class DenseRetriever:
    """ChromaDB dense retriever."""

    def __init__(self, indexer: ChromaIndexer) -> None:
        self.indexer = indexer

    def retrieve(self, query: str, top_k: int = 8, role: str = "public", filters: dict[str, Any] | None = None) -> list[RetrievalResult]:
        raw = self.indexer.similarity_search(query=query, top_k=top_k, where=build_chroma_where(role, filters))
        return [RetrievalResult(chunk_id=r["chunk_id"], text=r["text"], score=r["score"], metadata=r["metadata"], retriever="dense") for r in raw]
