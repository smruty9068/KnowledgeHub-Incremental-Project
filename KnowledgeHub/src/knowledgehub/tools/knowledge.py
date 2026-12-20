"""Business tool: search_knowledge."""

from typing import Any

from langchain_core.tools import tool

from knowledgehub.ingestion.indexer import ChromaIndexer
from knowledgehub.retrieval.retriever import UnifiedRetriever
from knowledgehub.schemas.tools import SearchKnowledgeInput

#knowledgehub contains 3 types of documents -- policy doc, sop doc, historical doc

def search_knowledge_fn(query: str, doc_type: str | None = None, role: str = "public", top_k: int = 4) -> dict[str, Any]:
    v = SearchKnowledgeInput(query=query, doc_type=doc_type, role=role, top_k=top_k)  # type: ignore[arg-type]
    retriever = UnifiedRetriever(indexer=ChromaIndexer())
    results, _ = retriever.retrieve(
        query=v.query,
        top_k=v.top_k,
        mode="hybrid",
        role=v.role,
        filters={"doc_type": v.doc_type} if v.doc_type else None,
    )
    return {
        "query": v.query,
        "results": [
            {"source": r.metadata.get("filename", "unknown"), "page": r.metadata.get("page", 1), "text": r.text}
            for r in results
        ],
    }


@tool("search_knowledge", args_schema=SearchKnowledgeInput)
def search_knowledge(query: str, doc_type: str | None = None, role: str = "public", top_k: int = 4) -> dict[str, Any]:
    """Search KnowledgeHub policy, SOP, and historical claim documents."""
    return search_knowledge_fn(query=query, doc_type=doc_type, role=role, top_k=top_k)
