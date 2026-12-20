"""Gemini embeddings and persistent ChromaDB indexing."""

from pathlib import Path
from typing import Any

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from knowledgehub.config.settings import get_settings
from knowledgehub.schemas.documents import IngestionReport


def get_embedding_provider() -> Embeddings:
    s = get_settings()
    return GoogleGenerativeAIEmbeddings(model=s.EMBEDDING_MODEL, google_api_key=s.GEMINI_API_KEY)


class ChromaIndexer:
    def __init__(self, persist_directory: str | Path | None = None, collection_name: str | None = None, embedding_provider: Embeddings | None = None) -> None:
        s = get_settings()
        self.persist_directory = Path(persist_directory or s.chroma_dir)
        self.collection_name = collection_name or s.CHROMA_COLLECTION
        self.embedding_provider = embedding_provider or get_embedding_provider()
        self.store = Chroma(collection_name=self.collection_name, embedding_function=self.embedding_provider, persist_directory=str(self.persist_directory))
        self.collection = self.store._collection

    def index_chunks(self, chunks: list[Document]) -> int:
        if chunks:
            self.store.add_documents(chunks, ids=[str(c.metadata["chunk_id"]) for c in chunks])
        return len(chunks)

    def similarity_search(self, query: str, top_k: int = 5, where: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        pairs = self.store.similarity_search_with_score(query, k=top_k, filter=where)
        return [{"chunk_id": d.metadata.get("chunk_id", ""), "text": d.page_content, "metadata": d.metadata, "distance": float(s), "score": max(0.0, 1.0 - float(s))} for d, s in pairs]

    def build_report(self, files_loaded: int, files_failed: int, errors: list[str], documents_count: int, chunks_count: int, chunk_strategy: str) -> IngestionReport:
        return IngestionReport(
            files_loaded=files_loaded, files_failed=files_failed, errors=errors, documents_count=documents_count,
            chunks_count=chunks_count, chunk_strategy=chunk_strategy, embedding_model=getattr(self.embedding_provider, "model", "unknown"),
            collection_name=self.collection_name, persist_directory=str(self.persist_directory),
        )
