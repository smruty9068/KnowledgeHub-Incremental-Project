"""KnowledgeHub FastAPI application entrypoint."""

from fastapi import FastAPI

from knowledgehub.api.routes import audit, claims, documents, knowledge, reviews
from knowledgehub.config.logging_config import configure_logging

configure_logging()

app = FastAPI(
    title="KnowledgeHub API",
    version="0.1.0",
    description="Enterprise RAG, tool-enabled agentic claims assessment, and HITL review API.",
)

app.include_router(documents.router)
app.include_router(knowledge.router)
app.include_router(claims.router)
app.include_router(reviews.router)
app.include_router(audit.router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
