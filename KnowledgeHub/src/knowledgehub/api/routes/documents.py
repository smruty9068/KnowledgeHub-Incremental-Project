"""FastAPI routes for document ingestion."""

from fastapi import APIRouter, Depends

from knowledgehub.api.dependencies import get_knowledge_service
from knowledgehub.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/ingest")
def ingest_documents(chunk_size: int = 600, chunk_overlap: int = 100, service: KnowledgeService = Depends(get_knowledge_service)):
    return service.ingest_all(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
