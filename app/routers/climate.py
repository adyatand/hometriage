import hashlib

from fastapi import APIRouter

from app.config import settings
from app.logutil import log_event
from app.models import ClimateAnalysis, ClimateRequest

router = APIRouter(prefix="/agents/climate", tags=["climate"])


def _analyze_from_address(address: str) -> ClimateAnalysis:
    h = int(hashlib.sha256(address.encode()).hexdigest()[:8], 16)
    flood_tier = ["low", "moderate", "elevated", "high"][h % 4]
    resilience = max(15, 95 - (h % 70))
    multiplier = 1.0 + (h % 40) / 100.0
    snippets = []
    if settings.vertex_search_placeholder:
        snippets = [
            "[Vertex AI Search placeholder] Hillsborough County flood zone guidance (demo).",
            "[Vertex AI Search placeholder] Tampa 2050 heat index summaries (demo).",
        ]
    return ClimateAnalysis(
        trace_id="",
        address=address,
        resilience_score_0_100=resilience,
        flood_risk_tier=flood_tier,
        heat_index_projection_note="2050 SSP2-4.5 style narrative (stub for hackathon).",
        insurance_premium_multiplier=round(multiplier, 3),
        grounding_snippets=snippets,
    )


@router.post("/analyze", response_model=ClimateAnalysis)
async def analyze(req: ClimateRequest) -> ClimateAnalysis:
    trace_id = req.trace_id or "no-trace"
    log_event(
        "climate_analyze_start",
        trace_id=trace_id,
        agent="climate",
        extra={"address": req.address},
    )
    out = _analyze_from_address(req.address)
    out.trace_id = trace_id
    log_event(
        "climate_analyze_complete",
        trace_id=trace_id,
        agent="climate",
        extra={
            "resilience_score_0_100": out.resilience_score_0_100,
            "flood_risk_tier": out.flood_risk_tier,
            "insurance_premium_multiplier": out.insurance_premium_multiplier,
        },
    )
    return out
