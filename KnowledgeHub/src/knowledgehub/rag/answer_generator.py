"""Grounded RAG answer generator using ChatGoogleGenerativeAI."""

from langchain_core.output_parsers import StrOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI

from knowledgehub.config.settings import get_settings
from knowledgehub.rag.citations import format_retrieved_context
from knowledgehub.rag.prompts import RAG_ANSWER_PROMPT
from knowledgehub.schemas.documents import RetrievalResult


def generate_grounded_answer(original_question: str, retrieved_chunks: list[RetrievalResult], history: str = "") -> tuple[str, bool]:
    if not retrieved_chunks and not history:
        return "Insufficient context in KnowledgeHub.", False
    s = get_settings()
    if s.has_live_gemini_key():
        llm = ChatGoogleGenerativeAI(model=s.GEMINI_MODEL, google_api_key=s.GEMINI_API_KEY, temperature=0)
        answer = (RAG_ANSWER_PROMPT | llm | StrOutputParser()).invoke(
            {"history": history or "None", "context": format_retrieved_context(retrieved_chunks), "original_question": original_question}
        ).strip()
        print("GEMINI ANSWER:", repr(answer))
        print("CHUNKS GIVEN TO GEMINI:", len(retrieved_chunks))
        return answer, "insufficient" not in answer.lower()
    top = retrieved_chunks[0]
    return f"Based on [{top.metadata.get('filename', 'unknown')}, p.{top.metadata.get('page', 1)}]: {top.text[:300]}", True
