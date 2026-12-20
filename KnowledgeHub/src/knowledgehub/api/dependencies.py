"""FastAPI dependency providers."""

from knowledgehub.observability.audit import AuditLogger
from knowledgehub.services.claim_service import ClaimService
from knowledgehub.services.knowledge_service import KnowledgeService
from knowledgehub.services.review_service import ReviewService
from knowledgehub.workflows.review_flow import HumanReviewFlow

knowledge_service = KnowledgeService()
review_flow = HumanReviewFlow()


def get_knowledge_service() -> KnowledgeService:
    return knowledge_service


def get_review_flow() -> HumanReviewFlow:
    return review_flow


def get_claim_service() -> ClaimService:
    return ClaimService(review_flow=review_flow)


def get_review_service() -> ReviewService:
    return ReviewService(review_flow=review_flow)


def get_audit_logger() -> AuditLogger:
    return AuditLogger()
