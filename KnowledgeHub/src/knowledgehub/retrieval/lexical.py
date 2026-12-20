"""Sparse BM25 lexical retrieval with metadata and access filtering."""

import re
from typing import Any

from rank_bm25 import BM25Okapi

from knowledgehub.retrieval.filters import matches_metadata
from knowledgehub.schemas.documents import RetrievalResult


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9\-]+", text.lower())


class LexicalRetriever:
    """BM25 keyword retriever over indexed chunks."""

    def __init__(self, chunks: list[dict[str, Any]] | None = None) -> None:
        self.chunks: list[dict[str, Any]] = []
        self.bm25: BM25Okapi | None = None
        if chunks:
            self.index_documents(chunks)

    def index_documents(self, chunks: list[dict[str, Any]]) -> None:
        self.chunks = list(chunks)
        tokenized = [tokenize(c.get("text", "")) for c in self.chunks]
        self.bm25 = BM25Okapi(tokenized) if tokenized else None

    def retrieve(self, query: str, top_k: int = 8, role: str = "public", filters: dict[str, Any] | None = None) -> list[RetrievalResult]:
        if not self.bm25 or not self.chunks:
            return []
        scores = self.bm25.get_scores(tokenize(query))
        results: list[RetrievalResult] = []
        for idx in sorted(range(len(scores)), key=lambda i: scores[i], reverse=True):
            chunk = self.chunks[idx]
            meta = chunk.get("metadata", {})
            if not matches_metadata(meta, role=role, filters=filters):
                continue
            if scores[idx] <= 0 and results:
                break
            results.append(RetrievalResult(chunk_id=str(chunk["chunk_id"]), text=str(chunk["text"]), score=float(scores[idx]), metadata=meta, retriever="bm25"))
            if len(results) >= top_k:
                break
        return results
