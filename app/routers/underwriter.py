import httpx
from fastapi import APIRouter

from app.config import settings
from app.logutil import log_event
from app.models import (
    ClimateAnalysis,
    ClimateRequest,
    DpaMatch,
    UnderwriterRequest,
    UnderwriterResult,
)

router = APIRouter(prefix="/agents/underwriter", tags=["underwriter"])

DPA_DB: list[DpaMatch] = [
    DpaMatch(program_id="SHIP-HILLS", name="Hillsborough SHIP (demo cap)", max_assistance=25_000),
    DpaMatch(program_id="FL-HHF", name="Florida HHF-style bridge (demo)", max_assistance=15_000),
    DpaMatch(program_id="CITY-TPA", name="City of Tampa DPA (demo)", max_assistance=10_000),
]


def _monthly_mortgage(principal: float, annual_rate: float, years: int) -> float:
    if principal <= 0:
        return 0.0
    r = annual_rate / 12.0
    n = years * 12
    if r <= 0:
        return principal / n
    return principal * (r * (1 + r) ** n) / ((1 + r) ** n - 1)


async def _handshake_climate(client: httpx.AsyncClient, address: str, trace_id: str) -> ClimateAnalysis:
    url = f"{settings.agent_base_url.rstrip('/')}/agents/climate/analyze"
    log_event(
        "handshake_start",
        trace_id=trace_id,
        agent="underwriter",
        extra={"target_agent": "climate", "url": url},
    )
    resp = await client.post(
        url,
        json=ClimateRequest(address=address, trace_id=trace_id).model_dump(),
        timeout=30.0,
    )
    resp.raise_for_status()
    data = ClimateAnalysis.model_validate(resp.json())
    log_event(
        "handshake_complete",
        trace_id=trace_id,
        agent="underwriter",
        extra={
            "target_agent": "climate",
            "insurance_premium_multiplier": data.insurance_premium_multiplier,
        },
    )
    return data


@router.post("/evaluate", response_model=UnderwriterResult)
async def evaluate(req: UnderwriterRequest) -> UnderwriterResult:
    trace_id = req.trace_id
    log_event("underwriter_start", trace_id=trace_id, agent="underwriter", extra={})

    async with httpx.AsyncClient() as client:
        climate = await _handshake_climate(client, req.address, trace_id)

    loan_amount = req.list_price * (1.0 - req.down_payment_pct)
    monthly_mortgage = _monthly_mortgage(loan_amount, req.mortgage_rate_annual, req.loan_term_years)
    monthly_taxes = req.annual_property_tax_estimate / 12.0
    baseline_insurance_annual = 0.012 * req.list_price
    annual_insurance = baseline_insurance_annual * climate.insurance_premium_multiplier
    monthly_insurance = annual_insurance / 12.0

    monthly_total = monthly_mortgage + monthly_taxes + monthly_insurance
    income_cap_monthly = settings.tampa_median_household_income_annual / 12.0
    threshold = settings.affordability_ratio_max * income_cap_monthly

    applied: list[DpaMatch] = []
    iterations = 0
    max_iterations = len(DPA_DB) + 1

    while monthly_total > threshold and iterations < max_iterations:
        log_event(
            "dpa_loop_iteration",
            trace_id=trace_id,
            agent="underwriter",
            extra={
                "iteration": iterations,
                "monthly_total": round(monthly_total, 2),
                "threshold": round(threshold, 2),
            },
        )
        if iterations >= len(DPA_DB):
            break
        grant = DPA_DB[iterations]
        applied.append(grant)
        extra_principal_reduction = min(grant.max_assistance, req.list_price * 0.2)
        loan_amount = max(0.0, loan_amount - extra_principal_reduction)
        monthly_mortgage = _monthly_mortgage(loan_amount, req.mortgage_rate_annual, req.loan_term_years)
        monthly_total = monthly_mortgage + monthly_taxes + monthly_insurance
        iterations += 1

    affordable = monthly_total <= threshold
    log_event(
        "underwriter_complete",
        trace_id=trace_id,
        agent="underwriter",
        extra={
            "affordable_at_30pct_rule": affordable,
            "dpa_loop_iterations": iterations,
        },
    )

    return UnderwriterResult(
        trace_id=trace_id,
        affordable_at_30pct_rule=affordable,
        monthly_payment_total=round(monthly_total, 2),
        monthly_income_threshold=round(threshold, 2),
        dpa_loop_iterations=iterations,
        applied_dpa=applied,
        climate=climate,
        notes="MVP: 30% of Tampa median monthly income vs PITI (insurance uses climate multiplier).",
    )
