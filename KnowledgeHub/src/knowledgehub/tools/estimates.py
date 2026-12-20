"""Business tools for deterministic repair cost estimation."""

import json
from pathlib import Path
from typing import Any

from langchain_core.tools import tool

from knowledgehub.schemas.tools import CalculateRepairEstimateInput


# ============================================================
# 1. EXISTING LABOUR RATES
# ============================================================

# Preserved for compatibility with the existing Gemini tool agent.

LABOR_RATES = {
    "body": 95.0,
    "paint": 85.0,
    "mechanical": 120.0,
    "glass": 75.0,
}


# ============================================================
# 2. RATE CARD CONFIGURATION
# ============================================================

RATE_CARD_FILE = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "synthetic_db"
    / "rate_card.json"
)


# ============================================================
# 3. EXISTING REPAIR ESTIMATION FUNCTION
# ============================================================

def calculate_repair_estimate_fn(
    labor_hours: float,
    labor_type: str = "body",
    parts_cost: float = 0.0,
    deductible: float = 500.0,
    include_adas: bool = False,
    vehicle_acv: float | None = None,
) -> dict[str, Any]:

    v = CalculateRepairEstimateInput(
        labor_hours=labor_hours,
        labor_type=labor_type,
        parts_cost=parts_cost,
        deductible=deductible,
        include_adas=include_adas,
    )

    labor_cost = round(
        v.labor_hours * LABOR_RATES.get(v.labor_type, 95.0),
        2,
    )

    paint_cost = (
        round(v.labor_hours * 38.0, 2)
        if v.labor_type in ("body", "paint")
        else 0.0
    )

    adas_fee = 350.0 if v.include_adas else 0.0

    gross = round(
        labor_cost
        + paint_cost
        + v.parts_cost
        + adas_fee,
        2,
    )

    return {
        "labor_cost": labor_cost,
        "paint_materials_cost": paint_cost,
        "parts_cost": round(v.parts_cost, 2),
        "adas_calibration_fee": adas_fee,
        "gross_estimate": gross,
        "deductible_applied": round(v.deductible, 2),
        "net_payout": round(
            max(0.0, gross - v.deductible),
            2,
        ),
    }


# ============================================================
# 4. NEW INDICATIVE ESTIMATE USING RATE CARD
# ============================================================

def calculate_indicative_estimate_fn(
    damage_type: str,
    vehicle_type: str,
    severity: str,
) -> dict[str, Any]:
    """
    Calculate indicative vehicle repair cost using rate_card.json.

    The estimate is independent of insurance coverage
    and does not represent an approved payout.
    """

    try:
        rate_card = json.loads(
            RATE_CARD_FILE.read_text(encoding="utf-8")
        )

    except (FileNotFoundError, json.JSONDecodeError) as error:
        return {
            "found": False,
            "error": f"Unable to load rate card: {error}",
        }

    # --------------------------------------------------------
    # 4.1 FIND DAMAGE TYPE
    # --------------------------------------------------------

    damage_type = damage_type.strip().lower()

    damage = rate_card.get(
        "damage_types",
        {},
    ).get(damage_type)

    if damage is None:
        return {
            "found": False,
            "error": (
                f"No repair rate configured for "
                f"damage type '{damage_type}'."
            ),
        }

    # --------------------------------------------------------
    # 4.2 FIND VEHICLE LABOUR RATE
    # --------------------------------------------------------

    labour_rates = rate_card.get(
        "labour_rate_per_hour",
        {},
    )

    vehicle_type = vehicle_type.strip()

    labour_rate = next(
        (
            rate
            for name, rate in labour_rates.items()
            if name.lower() == vehicle_type.lower()
        ),
        None,
    )

    if labour_rate is None:
        return {
            "found": False,
            "error": (
                f"No labour rate configured for "
                f"vehicle type '{vehicle_type}'."
            ),
        }

    # --------------------------------------------------------
    # 4.3 FIND SEVERITY MULTIPLIER
    # --------------------------------------------------------

    severity = severity.strip().lower()

    severity_multiplier = rate_card.get(
        "severity_multiplier",
        {},
    ).get(severity)

    if severity_multiplier is None:
        return {
            "found": False,
            "error": (
                f"No severity multiplier configured "
                f"for '{severity}'."
            ),
        }

    # --------------------------------------------------------
    # 4.4 CALCULATE PARTS COST
    # --------------------------------------------------------

    parts = damage.get("parts", {})

    parts_cost = round(
        sum(float(cost) for cost in parts.values()),
        2,
    )

    # --------------------------------------------------------
    # 4.5 CALCULATE LABOUR COST
    # --------------------------------------------------------

    labour_hours = float(
        damage.get("labour_hours", 0.0)
    )

    labour_cost = round(
        labour_hours * float(labour_rate),
        2,
    )

    # --------------------------------------------------------
    # 4.6 APPLY SEVERITY MULTIPLIER
    # --------------------------------------------------------

    base_cost = round(
        parts_cost + labour_cost,
        2,
    )

    adjusted_cost = round(
        base_cost * float(severity_multiplier),
        2,
    )

    # --------------------------------------------------------
    # 4.7 APPLY TAX
    # --------------------------------------------------------

    tax_rate = float(
        rate_card.get("tax_rate", 0.0)
    )

    tax_amount = round(
        adjusted_cost * tax_rate,
        2,
    )

    # --------------------------------------------------------
    # 4.8 FINAL INDICATIVE REPAIR ESTIMATE
    # --------------------------------------------------------

    indicative_estimate = round(
        adjusted_cost + tax_amount,
        2,
    )

    return {
        "found": True,
        "rate_card_id": rate_card.get("rate_card_id"),
        "currency": rate_card.get("currency", "INR"),
        "damage_type": damage_type,
        "vehicle_type": vehicle_type,
        "severity": severity,
        "parts_breakdown": parts,
        "parts_cost": parts_cost,
        "labour_hours": labour_hours,
        "labour_rate": float(labour_rate),
        "labour_cost": labour_cost,
        "base_cost": base_cost,
        "severity_multiplier": float(severity_multiplier),
        "adjusted_cost": adjusted_cost,
        "tax_rate": tax_rate,
        "tax_amount": tax_amount,
        "indicative_estimate": indicative_estimate,
        "calculation_note": rate_card.get(
            "calculation_note",
            "Indicative repair estimate only.",
        ),
    }


# ============================================================
# 5. EXISTING LANGCHAIN REPAIR TOOL
# ============================================================

@tool(
    "calculate_repair_estimate",
    args_schema=CalculateRepairEstimateInput,
)
def calculate_repair_estimate(
    labor_hours: float,
    labor_type: str = "body",
    parts_cost: float = 0.0,
    deductible: float = 500.0,
    include_adas: bool = False,
    vehicle_acv: float | None = None,
) -> dict[str, Any]:
    """Calculate deterministic repair estimate and net payout."""

    return calculate_repair_estimate_fn(
        labor_hours=labor_hours,
        labor_type=labor_type,
        parts_cost=parts_cost,
        deductible=deductible,
        include_adas=include_adas,
        vehicle_acv=vehicle_acv,
    )