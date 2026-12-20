"""Application service for document ingestion, RAG Q&A, and bounded research."""

from typing import Any

from knowledgehub.agents.assessment_coordinator import AssessmentCoordinator
from knowledgehub.config.settings import get_settings
from knowledgehub.ingestion.chunking import chunk_documents
from knowledgehub.ingestion.indexer import ChromaIndexer
from knowledgehub.ingestion.loaders import load_directory
from knowledgehub.ingestion.metadata import normalize_metadata_batch
from knowledgehub.ingestion.normalizer import normalize_documents
from knowledgehub.memory.conversation import ConversationMemory
from knowledgehub.rag.chain import KnowledgeHubRAGChain
from knowledgehub.retrieval.retriever import UnifiedRetriever
from knowledgehub.schemas.assessment import ResearchSynthesis
from knowledgehub.schemas.documents import IngestionReport, RAGResponse


class KnowledgeService:
    def __init__(self, indexer: ChromaIndexer | None = None) -> None:
        self.settings = get_settings()
        self.indexer = indexer or ChromaIndexer()
        self.retriever = UnifiedRetriever(indexer=self.indexer)
        self.memory = ConversationMemory()
        self.rag_chain = KnowledgeHubRAGChain(retriever=self.retriever, memory=self.memory)
        self.coordinator = AssessmentCoordinator()

    def ingest_all(self, chunk_size: int = 600, chunk_overlap: int = 100) -> IngestionReport:
        docs = load_directory(self.settings.raw_data_dir)
        enriched = normalize_metadata_batch(normalize_documents(docs))
        chunks = chunk_documents(enriched, strategy="recursive", chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        self.indexer.index_chunks(chunks)
        self.retriever = UnifiedRetriever(indexer=self.indexer)
        self.rag_chain.retriever = self.retriever
        return self.indexer.build_report(
            files_loaded=len({d.metadata.get("source") for d in docs}),
            files_failed=0, errors=[], documents_count=len(enriched),
            chunks_count=len(chunks), chunk_strategy=f"recursive_{chunk_size}_{chunk_overlap}",
        )

    def ask(self, question: str, session_id: str = "default", role: str = "public",
            filters: dict[str, Any] | None = None, top_k: int = 5, use_reranker: bool = True) -> RAGResponse:
        return self.rag_chain.invoke(question=question, session_id=session_id, role=role, filters=filters, top_k=top_k, use_reranker=use_reranker)

    def research(self, question: str, role: str = "adjuster") -> ResearchSynthesis:
        return self.coordinator.run_bounded_research(question=question, role=role)
