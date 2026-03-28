from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter(tags=["discovery"])


@router.get("/.well-known/agent.json")
def agent_descriptor() -> JSONResponse:
    """Capability manifest for agent discovery (e.g. Google ADK)."""
    body = {
        "schema_version": "1.0",
        "name": "HomeTriage",
        "description": "Multi-agent workforce for CLT property triage (hackathon MVP).",
        "agents": [
            {
                "id": "scout",
                "role": "Property discovery (parallel listing + proximity)",
                "endpoint": {"method": "POST", "path": "/agents/scout/discover"},
            },
            {
                "id": "underwriter",
                "role": "Affordability + DPA loop; handshakes climate for insurance multiplier",
                "endpoint": {"method": "POST", "path": "/agents/underwriter/evaluate"},
            },
            {
                "id": "climate",
                "role": "Resilience score + insurance premium multiplier (grounding placeholder)",
                "endpoint": {"method": "POST", "path": "/agents/climate/analyze"},
            },
            {
                "id": "closer",
                "role": "Markdown purchase offer with climate contingencies",
                "endpoint": {"method": "POST", "path": "/agents/closer/draft-offer"},
            },
        ],
    }
    return JSONResponse(content=body)
