"""Simple claim and policy schemas."""

from pydantic import BaseModel, ConfigDict


class ClaimRecord(BaseModel):
    model_config = ConfigDict(extra="allow")

    claim_id: str
    policy_number: str
    incident_date: str = ""
    claim_status: str = "registered"
    damage_type: str = ""
    estimated_damage_amount: float = 0.0


class PolicyRecord(BaseModel):
    model_config = ConfigDict(extra="allow")

    policy_number: str
    policy_type: str = "comprehensive"
    document_id: str = ""
    insured_declared_value: float = 0.0
    deductible_inr: float = 0.0
    status: str = "active"


class CoverageCheckResult(BaseModel):
    policy_id: str
    peril: str
    is_active: bool
    is_covered: bool
    deductible: float
    coverage_limit: float
    reason: str
