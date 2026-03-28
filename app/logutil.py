import logging
import uuid
from typing import Any

logger = logging.getLogger("hometriage")


def new_trace_id() -> str:
    return str(uuid.uuid4())


def log_event(
    event: str,
    *,
    trace_id: str,
    agent: str,
    extra: dict[str, Any] | None = None,
) -> None:
    payload = {"event": event, "trace_id": trace_id, "agent": agent}
    if extra:
        payload.update(extra)
    logger.info("%s", payload)
