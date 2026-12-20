"""History-aware query contextualisation using ChatGoogleGenerativeAI + LCEL."""

from langchain_core.output_parsers import StrOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI

from knowledgehub.config.settings import get_settings
from knowledgehub.memory.conversation import ConversationTurn
from knowledgehub.rag.prompts import QUERY_REWRITE_PROMPT


def contextualise_query(question: str, history: list[ConversationTurn], use_llm: bool = True) -> str:
    if not history:
        return question
    settings = get_settings()
    if use_llm and settings.has_live_gemini_key():
        llm = ChatGoogleGenerativeAI(model=settings.GEMINI_MODEL, google_api_key=settings.GEMINI_API_KEY, temperature=0)
        history_text = "\n".join(f"{t.role.upper()}: {t.content}" for t in history[-6:])
        rewritten = (QUERY_REWRITE_PROMPT | llm | StrOutputParser()).invoke({"history": history_text, "question": question}).strip()
        if rewritten:
            return rewritten
    user_turns = [t.content for t in history if t.role == "user"]
    return f"{user_turns[-1]} {question}".strip() if user_turns else question
