"""Pydantic schemas for documents, ingestion, retrieval, and RAG responses."""

from typing import Any

from pydantic import BaseModel, Field


class DocumentMetadata(BaseModel):
    source: str
    filename: str
    doc_type: str = "unknown"
    page: int = 1
    effective_date: str = "2025-01-01"
    access_role: str = "public"
    doc_id: str = ""
    chunk_index: int = 0
    chunk_id: str = ""


class IngestionReport(BaseModel):
    files_loaded: int
    files_failed: int
    errors: list[str] = Field(default_factory=list)
    documents_count: int
    chunks_count: int
    chunk_strategy: str
    embedding_model: str
    collection_name: str
    persist_directory: str


class RetrievalResult(BaseModel):
    chunk_id: str
    text: str
    score: float
    metadata: dict[str, Any] = Field(default_factory=dict)
    retriever: str = "hybrid"


class Citation(BaseModel):
    source: str
    page: int = 1
    doc_type: str = "unknown"
    chunk_id: str = ""
    excerpt: str = ""


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1)
    session_id: str = "default"
    role: str = "public"
    filters: dict[str, Any] = Field(default_factory=dict)
    top_k: int = Field(default=5, ge=1, le=20)
    use_reranker: bool = True


class RAGResponse(BaseModel):
    question: str
    contextualised_query: str
    answer: str
    sufficient_context: bool
    citations: list[Citation] = Field(default_factory=list)
    retrieved_chunks: list[RetrievalResult] = Field(default_factory=list)
    cache_hit: bool = False
    session_id: str = "default"
