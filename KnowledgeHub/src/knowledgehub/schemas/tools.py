"""Typed Pydantic input/output schemas for business tools."""

from typing import Literal

from pydantic import BaseModel, Field


class GetClaimDetailsInput(BaseModel):
    claim_id: str = Field(..., min_length=3, description="Unique claim identifier, e.g. CLM-2025-1001")


class LookupPolicyCoverageInput(BaseModel):
    policy_id: str = Field(..., min_length=3, description="Policy identifier, e.g. POL-AUTO-2025-001")
    peril: str = Field(..., min_length=2, description="Loss peril, e.g. theft, collision, glass")


class CalculateRepairEstimateInput(BaseModel):
    labor_hours: float = Field(..., gt=0, le=500)
    labor_type: Literal["body", "paint", "mechanical", "glass"] = "body"
    parts_cost: float = Field(..., ge=0)
    deductible: float = Field(default=500.0, ge=0)
    include_adas: bool = False
    vehicle_acv: float | None = Field(default=None, gt=0)


class RepairEstimateOutput(BaseModel):
    labor_cost: float
    paint_materials_cost: float
    parts_cost: float
    adas_calibration_fee: float
    gross_estimate: float
    deductible_applied: float
    net_payout: float
    total_loss_triggered: bool = False


class SearchKnowledgeInput(BaseModel):
    query: str = Field(..., min_length=2)
    doc_type: Literal["policy", "sop", "historical_claim"] | None = None
    role: Literal["public", "adjuster", "supervisor"] = "public"
    top_k: int = Field(default=4, ge=1, le=10)
