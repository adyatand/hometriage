import asyncio
import hashlib
import logging

from fastapi import APIRouter

from app.config import settings
from app.logutil import log_event, new_trace_id
from app.models import ListingStub, PropertyDiscoveryReport, ProximityScores, ScoutRequest

router = APIRouter(prefix="/agents/scout", tags=["scout"])
logger = logging.getLogger("hometriage")


async def _fetch_listings_stub(req: ScoutRequest, trace_id: str) -> list[ListingStub]:
    log_event(
        "parallel_task_start",
        trace_id=trace_id,
        agent="scout",
        extra={"task": "listings", "sources": ["rentcast_stub", "zillow_stub"]},
    )
    await asyncio.sleep(0.05)
    seed = (req.address_hint or "tampa") + str(req.max_price or 250000)
    h = int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16)
    price = float(req.max_price or (180_000 + (h % 80_000)))
    listings = [
        ListingStub(
            source="rentcast_stub",
            address=req.address_hint or "4200 N Nebraska Ave, Tampa, FL",
            list_price=price,
            beds=3,
            baths=2.0,
            sqft=1200 + (h % 400),
        ),
        ListingStub(
            source="zillow_stub",
            address="810 E Annie St, Tampa, FL",
            list_price=max(120_000, price - 15_000),
            beds=2,
            baths=1.0,
            sqft=980,
        ),
    ]
    log_event(
        "parallel_task_end",
        trace_id=trace_id,
        agent="scout",
        extra={"task": "listings", "count": len(listings)},
    )
    return listings


async def _fetch_proximity_stub(address_hint: str | None, trace_id: str) -> ProximityScores:
    log_event(
        "parallel_task_start",
        trace_id=trace_id,
        agent="scout",
        extra={"task": "maps_proximity"},
    )
    await asyncio.sleep(0.05)
    key = (address_hint or "tampa").encode()
    h = int(hashlib.sha256(key).hexdigest()[:8], 16)
    scores = ProximityScores(
        transit_score_0_100=40 + (h % 45),
        grocery_minutes=4.0 + (h % 12),
        school_rating_0_10=5.0 + (h % 40) / 10.0,
    )
    log_event(
        "parallel_task_end",
        trace_id=trace_id,
        agent="scout",
        extra={"task": "maps_proximity", "transit": scores.transit_score_0_100},
    )
    return scores


@router.post("/discover", response_model=PropertyDiscoveryReport)
async def discover(req: ScoutRequest) -> PropertyDiscoveryReport:
    trace_id = req.trace_id or new_trace_id()
    log_event("scout_start", trace_id=trace_id, agent="scout", extra={"request": req.model_dump()})

    listings_task = asyncio.create_task(_fetch_listings_stub(req, trace_id))
    proximity_task = asyncio.create_task(_fetch_proximity_stub(req.address_hint, trace_id))
    listings, proximity = await asyncio.gather(listings_task, proximity_task)

    log_event(
        "scout_parallel_join",
        trace_id=trace_id,
        agent="scout",
        extra={"listings": len(listings)},
    )

    report = PropertyDiscoveryReport(
        trace_id=trace_id,
        listings=listings,
        proximity=proximity,
        notes="MVP: parallel listing + proximity stubs (swap for RentCast/Zillow/Maps APIs).",
    )
    log_event("scout_complete", trace_id=trace_id, agent="scout", extra={})
    return report
