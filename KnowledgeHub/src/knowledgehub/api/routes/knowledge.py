"""FastAPI routes for RAG Q&A, /chat with tool calls, and bounded research."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import re
from knowledgehub.agents.assessment_coordinator import AssessmentCoordinator

from knowledgehub.agents.gemini_tool_agent import GeminiToolAgent
from knowledgehub.api.dependencies import get_knowledge_service
from knowledgehub.memory.conversation import ConversationMemory
from knowledgehub.retrieval.filters import InvalidFilterError
from knowledgehub.schemas.documents import QueryRequest, RAGResponse
from knowledgehub.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/knowledge", tags=["knowledge"])
chat_memory = ConversationMemory()


class ChatRequest(BaseModel):
    question: str
    session_id: str = "default"


@router.post("/chat")
def chat(request: ChatRequest):
    """Simple /chat endpoint: fetches session history and runs tool-enabled Gemini agent."""
    agent = GeminiToolAgent(max_steps=5, memory=chat_memory)
    return agent.run(user_query=request.question, session_id=request.session_id)


@router.post("/ask", response_model=RAGResponse)
def ask_knowledge(request: QueryRequest, service: KnowledgeService = Depends(get_knowledge_service)) -> RAGResponse:
    try:
        return service.ask(request.question, request.session_id, request.role, request.filters, request.top_k, request.use_reranker)
    except InvalidFilterError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/research")
def research_knowledge(request: QueryRequest, service: KnowledgeService = Depends(get_knowledge_service)):
    try:
        return service.research(question=request.question, role=request.role)
    except InvalidFilterError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc




@router.post("/multi-agent")
def multi_agent_assessment(request: ChatRequest):

    match = re.search(
        r"\bCLM-\d+\b",
        request.question,
        flags=re.IGNORECASE
    )

    if not match:
        raise HTTPException(
            status_code=400,
            detail="Please provide a valid claim ID."
        )

    claim_id = match.group().upper()

    coordinator = AssessmentCoordinator()

    assessment = coordinator.assess_claim(
        claim_id=claim_id,
        role="adjuster"
    )

    return {
        "claim_id": claim_id,
        "answer": assessment.model_dump(),
        "agents_used": [
            "AssessmentCoordinator",
            "EvidenceSpecialist",
            "PolicySpecialist"
        ]
    }
