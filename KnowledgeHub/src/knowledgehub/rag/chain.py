"""RAG chain with session memory and hybrid retrieval."""

from typing import Any
from knowledgehub.retrieval.retriever import normalize_query
from langchain_core.runnables import RunnableLambda

from knowledgehub.memory.conversation import ConversationMemory
from knowledgehub.rag.answer_generator import generate_grounded_answer
from knowledgehub.rag.citations import build_citations
from knowledgehub.rag.query_rewriter import contextualise_query
from knowledgehub.retrieval.retriever import UnifiedRetriever
from knowledgehub.schemas.documents import QueryRequest, RAGResponse


class KnowledgeHubRAGChain:
    def __init__(self, retriever: UnifiedRetriever, memory: ConversationMemory | None = None) -> None:
        self.retriever = retriever
        self.memory = memory or ConversationMemory()
        self.runnable = RunnableLambda(self._execute)

    def _execute(self, req: QueryRequest) -> RAGResponse:
        history = self.memory.get_history(req.session_id)
        history_text = self.memory.format_history(req.session_id)
        normalized_question = normalize_query(req.question)
        contextualised = contextualise_query(
            normalized_question, history
        )
        chunks, cache_hit = self.retriever.retrieve(contextualised, top_k=req.top_k, mode="hybrid", role=req.role, filters=req.filters, use_reranker=req.use_reranker)
        print("QUESTION:", req.question)
        print("SESSION ID:", req.session_id)
        print("HISTORY:", history_text)
        print("CONTEXTUALISED:", contextualised)
        print("RETRIEVED CHUNKS:", len(chunks))
        for i, chunk in enumerate(chunks):
            print(f"\nCHUNK {i+1}")
            print("SOURCE:", chunk.metadata.get("filename"))
            print("TEXT:", chunk.text[:1000])
            print("-" * 40)
        answer, sufficient = generate_grounded_answer(
            normalized_question,
            chunks,
            history=history_text
        )
        self.memory.add_turn(req.session_id, "user", req.question)
        self.memory.add_turn(req.session_id, "assistant", answer)
        return RAGResponse(
            question=req.question, contextualised_query=contextualised, answer=answer,
            sufficient_context=sufficient, citations=build_citations(chunks) if sufficient else [],
            retrieved_chunks=chunks, cache_hit=cache_hit, session_id=req.session_id,
        )

    def invoke(self, question: str, session_id: str = "default", role: str = "public",
               filters: dict[str, Any] | None = None, top_k: int = 5, use_reranker: bool = True) -> RAGResponse:
        return self.runnable.invoke(QueryRequest(question=question, session_id=session_id, role=role, filters=filters or {}, top_k=top_k, use_reranker=use_reranker))
