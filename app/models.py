from pydantic import BaseModel, Field


class ScoutRequest(BaseModel):
    trace_id: str | None = None
    address_hint: str | None = None
    max_price: float | None = None


class ListingStub(BaseModel):
    source: str
    address: str
    list_price: float
    beds: int = 3
    baths: float = 2.0
    sqft: int | None = None


class ProximityScores(BaseModel):
    transit_score_0_100: int
    grocery_minutes: float
    school_rating_0_10: float


class PropertyDiscoveryReport(BaseModel):
    trace_id: str
    listings: list[ListingStub]
    proximity: ProximityScores
    notes: str


class ClimateRequest(BaseModel):
    address: str
    trace_id: str = ""


class ClimateAnalysis(BaseModel):
    trace_id: str
    address: str
    resilience_score_0_100: int
    flood_risk_tier: str
    heat_index_projection_note: str
    insurance_premium_multiplier: float = Field(
        ge=0.5,
        le=3.0,
        description="Multiplier applied to baseline annual insurance estimate.",
    )
    grounding_snippets: list[str] = Field(
        default_factory=list,
        description="Placeholder for Vertex AI Search grounding snippets.",
    )


class UnderwriterRequest(BaseModel):
    trace_id: str
    address: str
    list_price: float
    annual_property_tax_estimate: float
    down_payment_pct: float = 0.05
    mortgage_rate_annual: float = 0.065
    loan_term_years: int = 30


class DpaMatch(BaseModel):
    program_id: str
    name: str
    max_assistance: float


class UnderwriterResult(BaseModel):
    trace_id: str
    affordable_at_30pct_rule: bool
    monthly_payment_total: float
    monthly_income_threshold: float
    dpa_loop_iterations: int
    applied_dpa: list[DpaMatch]
    climate: ClimateAnalysis
    notes: str


class TriagePackage(BaseModel):
    trace_id: str
    discovery: PropertyDiscoveryReport
    underwriting: UnderwriterResult


class WorkflowTriageRequest(BaseModel):
    address_hint: str | None = None
    max_price: float | None = None


class CloserRequest(BaseModel):
    triage: TriagePackage
    buyer_legal_name: str = "Tampa Bay Community Land Trust (demo)"


class CloserResult(BaseModel):
    trace_id: str
    purchase_offer_markdown: str
