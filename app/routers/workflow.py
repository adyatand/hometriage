import httpx
from fastapi import APIRouter

from app.config import settings
from app.logutil import log_event, new_trace_id
from app.models import (
    CloserRequest,
    CloserResult,
    PropertyDiscoveryReport,
    ScoutRequest,
    TriagePackage,
    UnderwriterRequest,
    UnderwriterResult,
    WorkflowTriageRequest,
)

router = APIRouter(prefix="/workflow", tags=["workflow"])


@router.post("/triage", response_model=CloserResult)
async def run_triage(body: WorkflowTriageRequest) -> CloserResult:
    """End-to-end demo: Scout → Underwriter (handshake Climate) → Closer via HTTP."""
    base = settings.agent_base_url.rstrip("/")
    trace_id = new_trace_id()
    log_event("workflow_start", trace_id=trace_id, agent="workflow", extra={})

    async with httpx.AsyncClient(base_url=base) as client:
        scout_resp = await client.post(
            "/agents/scout/discover",
            json=ScoutRequest(
                trace_id=trace_id,
                address_hint=body.address_hint,
                max_price=body.max_price,
            ).model_dump(),
            timeout=60.0,
        )
        scout_resp.raise_for_status()
        discovery = PropertyDiscoveryReport.model_validate(scout_resp.json())

        listing = discovery.listings[0]
        uw_body = UnderwriterRequest(
            trace_id=trace_id,
            address=listing.address,
            list_price=listing.list_price,
            annual_property_tax_estimate=0.012 * listing.list_price,
        )
        uw_resp = await client.post(
            "/agents/underwriter/evaluate",
            json=uw_body.model_dump(),
            timeout=60.0,
        )
        uw_resp.raise_for_status()
        underwriting = UnderwriterResult.model_validate(uw_resp.json())

        triage = TriagePackage(trace_id=trace_id, discovery=discovery, underwriting=underwriting)
        closer_resp = await client.post(
            "/agents/closer/draft-offer",
            json=CloserRequest(triage=triage).model_dump(),
            timeout=60.0,
        )
        closer_resp.raise_for_status()
        out = CloserResult.model_validate(closer_resp.json())

    log_event("workflow_complete", trace_id=trace_id, agent="workflow", extra={})
    return out
