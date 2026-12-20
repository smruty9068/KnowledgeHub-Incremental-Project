"""Unified retrieval using dense search, BM25, and RRF."""

import re
from typing import Any

from knowledgehub.ingestion.indexer import ChromaIndexer
from knowledgehub.retrieval.dense import DenseRetriever
from knowledgehub.retrieval.filters import (
    validate_filters,
    matches_metadata,
)
from knowledgehub.retrieval.fusion import reciprocal_rank_fusion
from knowledgehub.retrieval.lexical import LexicalRetriever
from knowledgehub.schemas.documents import RetrievalResult


def normalize_query(query: str) -> str:
    """Normalize policy IDs regardless of capitalization."""
    return re.sub(
        r"\bpol[\s-]*(\d+)\b",
        lambda match: f"POL-{match.group(1)}",
        query,
        flags=re.IGNORECASE,
    )


class UnifiedRetriever:

    def __init__(self, indexer: ChromaIndexer) -> None:

        self.dense = DenseRetriever(indexer=indexer)

        raw = indexer.collection.get(
            include=["documents", "metadatas"]
        )

        chunks = [
            {
                "chunk_id": cid,
                "text": doc,
                "metadata": meta or {},
            }
            for cid, doc, meta in zip(
                raw.get("ids", []),
                raw.get("documents", []),
                raw.get("metadatas", []),
            )
        ]

        # Preserve indexed chunks for targeted policy retrieval.
        self.chunks = chunks

        self.lexical = LexicalRetriever(chunks=chunks)

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        mode: str = "hybrid",
        role: str = "public",
        filters: dict[str, Any] | None = None,
        use_reranker: bool = False,
    ) -> tuple[list[RetrievalResult], bool]:

        # Normalize policy IDs.
        query = normalize_query(query)

        clean = validate_filters(filters)

        # Preserve existing dense retrieval.
        if mode == "dense":
            return self.dense.retrieve(
                query,
                top_k=top_k,
                role=role,
                filters=clean,
            ), False

        # Preserve existing BM25 retrieval.
        if mode == "lexical":
            return self.lexical.retrieve(
                query,
                top_k=top_k,
                role=role,
                filters=clean,
            ), False

        # Existing hybrid retrieval.
        dense_res = self.dense.retrieve(
            query,
            top_k=top_k * 2,
            role=role,
            filters=clean,
        )

        bm25_res = self.lexical.retrieve(
            query,
            top_k=top_k * 2,
            role=role,
            filters=clean,
        )

        hybrid_results = reciprocal_rank_fusion(
            [dense_res, bm25_res],
            top_k=top_k,
        )

        # Detect explicitly mentioned policy IDs.
        policy_ids = list(
            dict.fromkeys(
                re.findall(
                    r"\bPOL-\d+\b",
                    query,
                    flags=re.IGNORECASE,
                )
            )
        )

        # Ordinary questions continue using the original pipeline.
        if len(policy_ids) <= 1:
            return hybrid_results, False

        # Ensure each requested policy is represented when accessible.
        selected = []
        seen = set()

        for policy_id in policy_ids:

            matching_chunks = [
                chunk
                for chunk in self.chunks
                if (
                    str(
                        chunk["metadata"].get("filename", "")
                    ).upper().startswith(
                        policy_id.upper() + "_"
                    )
                    and matches_metadata(
                        chunk["metadata"],
                        role=role,
                        filters=clean,
                    )
                )
            ]

            # Prefer TXT over duplicate PDF versions.
            matching_chunks.sort(
                key=lambda chunk: (
                    not str(
                        chunk["metadata"].get("filename", "")
                    ).lower().endswith(".txt"),
                    str(chunk["chunk_id"]),
                )
            )

            # Reserve one relevant chunk for each policy.
            if matching_chunks:

                chunk = matching_chunks[0]
                cid = chunk["chunk_id"]

                if cid not in seen:

                    selected.append(
                        RetrievalResult(
                            chunk_id=cid,
                            text=chunk["text"],
                            metadata=chunk["metadata"],
                            score=1.0,
                        )
                    )

                    seen.add(cid)

        # Do not replace hybrid results with incomplete policy coverage.
        if len(selected) != len(policy_ids):
            return hybrid_results, False

        # Fill remaining positions using existing hybrid ranking.
        for result in hybrid_results:

            if len(selected) >= top_k:
                break

            if result.chunk_id not in seen:

                selected.append(result)
                seen.add(result.chunk_id)

        return selected[:top_k], False