# pyrefly: ignore [missing-import]
from datetime import UTC, datetime
from typing import Any

# pyrefly: ignore [missing-import]
from fastapi import FastAPI, Response, status

from composer import VeraComposer
from models import (
    ContextRequest,
    ContextResponse,
    HealthResponse,
    MetadataResponse,
    ReplyRequest,
    ReplyResponse,
    TickRequest,
    TickResponse,
)
from storage import ContextStore

# Initialize the global application
app = FastAPI(
    title="Vera Message Engine",
    version="1.0.0",
    description="Magicpin Vera AI Growth Assistant Backend Engine",
)

# Instantiate the singleton in-memory ContextStore and the VeraComposer coordinator
store = ContextStore()
composer = VeraComposer(store)


@app.get("/")
def root() -> dict[str, str]:
    """
    Root endpoint verifying the bot is online.
    """
    return {"message": "Vera Message Engine is running!"}


@app.get("/v1/healthz", response_model=HealthResponse)
def health() -> HealthResponse:
    """
    Liveness probe returning current server status, uptime in seconds,
    and granular counts of loaded contexts per scope.
    """
    uptime = int((datetime.now(UTC) - store.started_at).total_seconds())
    counts = store.total_counts()

    return HealthResponse(
        status="ok",
        uptime_seconds=uptime,
        contexts_loaded=counts,
    )


@app.get("/v1/metadata", response_model=MetadataResponse)
def metadata() -> MetadataResponse:
    """
    Returns required bot metadata including team description, version details,
    and approach rationale.
    """
    return MetadataResponse(
        team_name="Vera Builders",
        team_members=["Principal Engineer"],
        model="DeterministicStrategyEngine-v1",
        approach=(
            "A deterministic, in-memory Strategy Engine that maps trigger categories to specialized strategy classes "
            "and composes high-specificity messaging in English or Hinglish code-mix. Features automated auto-reply "
            "loops detection and fast intent-to-action transition handling."
        ),
        contact_email="architect@magicpin.ai",
        version="1.0.0",
        submitted_at=datetime(2026, 7, 4, 0, 0, 0, tzinfo=UTC),
    )


@app.post("/v1/context", response_model=ContextResponse)
def push_context(context: ContextRequest, response: Response) -> ContextResponse:
    """
    Accepts incoming context data updates, validates versions atomically,
    and returns confirmation status. Yields 409 Conflict if incoming data is stale.
    """
    res = store.store(context)

    if not res.accepted:
        if res.reason == "stale_version":
            response.status_code = status.HTTP_409_CONFLICT
        else:
            response.status_code = status.HTTP_400_BAD_REQUEST

    return res


@app.post("/v1/tick", response_model=TickResponse)
def tick(request: TickRequest) -> TickResponse:
    """
    Periodic wake-up endpoint. Scores all strategies for active triggers,
    deduplicates campaigns, and yields outbound message actions.
    """
    return composer.handle_tick(request)


@app.post("/v1/reply", response_model=ReplyResponse)
def reply(request: ReplyRequest) -> ReplyResponse:
    """
    Incoming conversation replies handler. Decides next steps (send message,
    wait, or end) based on auto-reply checks, hostile content, and intent transitions.
    """
    return composer.handle_reply(request)