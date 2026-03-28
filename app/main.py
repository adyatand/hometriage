import logging

from fastapi import FastAPI

from app.routers import climate, closer, scout, underwriter, well_known, workflow

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
)
for name in ("hometriage", "uvicorn"):
    logging.getLogger(name).setLevel(logging.INFO)

app = FastAPI(
    title="HomeTriage",
    description="CLT multi-agent API (hackathon MVP).",
    version="0.1.0",
)

app.include_router(well_known.router)
app.include_router(scout.router)
app.include_router(climate.router)
app.include_router(underwriter.router)
app.include_router(closer.router)
app.include_router(workflow.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
