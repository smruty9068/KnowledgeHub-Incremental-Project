"""Source formatting and citation extraction."""

from knowledgehub.schemas.documents import Citation, RetrievalResult


def format_retrieved_context(results: list[RetrievalResult]) -> str:
    return "\n\n".join(
        f"[{r.metadata.get('filename', 'unknown')}, p.{r.metadata.get('page', 1)}] {r.text}"
        for r in results
    )


def build_citations(results: list[RetrievalResult]) -> list[Citation]:
    seen: set[str] = set()
    citations: list[Citation] = []
    for r in results:
        if r.chunk_id in seen:
            continue
        seen.add(r.chunk_id)
        citations.append(Citation(
            source=str(r.metadata.get("filename", "unknown")),
            page=int(r.metadata.get("page", 1)),
            doc_type=str(r.metadata.get("doc_type", "unknown")),
            chunk_id=r.chunk_id,
            excerpt=r.text[:160],
        ))
    return citations
