"""Unit tests for typed business tools and Pydantic validation (Day 35)."""

import pytest
from pydantic import ValidationError

from knowledgehub.tools.claims import get_claim_details_fn
from knowledgehub.tools.estimates import calculate_repair_estimate_fn
from knowledgehub.tools.policy import lookup_policy_coverage_fn


def test_get_claim_details_valid_and_missing():
    ok = get_claim_details_fn("CLM-1001")
    assert ok["found"] is True
    assert ok["claim"]["claim_status"] in ("registered", "approved", "rejected")

    missing = get_claim_details_fn("CLM-9999-0000")
    assert missing["found"] is False


def test_lookup_policy_coverage():
    res = lookup_policy_coverage_fn("POLICY-5001", "windscreen")
    assert res["found"] is True
    assert res["coverage"]["is_covered"] is True
    assert res["coverage"]["deductible"] == 2000.0


def test_calculate_repair_estimate_deterministic():
    # 10h body ($95/h = $950) + paint materials ($38/h * 10 = $380) + parts ($1200) + ADAS ($350) = $2880 - $500 = $2380
    out = calculate_repair_estimate_fn(
        labor_hours=10.0,
        labor_type="body",
        parts_cost=1200.0,
        deductible=500.0,
        include_adas=True,
    )
    assert out["gross_estimate"] == 2880.0
    assert out["net_payout"] == 2380.0


def test_malformed_tool_input_raises_validation_error():
    with pytest.raises(ValidationError):
        calculate_repair_estimate_fn(labor_hours=-5.0, parts_cost=100.0)
