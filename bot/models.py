from datetime import UTC
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ContextRequest(BaseModel):
    """
    Payload schema for incoming context data updates via POST /v1/context.
    """
    model_config = ConfigDict(extra="ignore")

    scope: Literal["category", "merchant", "customer", "trigger"] = Field(
        ...,
        description="The scope / namespace of the context being pushed."
    )
    context_id: str = Field(
        ...,
        description="Unique identifier for the context item within its scope."
    )
    version: int = Field(
        ...,
        description="Version number of the context payload. Higher replaces lower."
    )
    payload: dict[str, Any] = Field(
        ...,
        description="The actual context payload data matching the scope's schema."
    )
    delivered_at: datetime = Field(
        ...,
        description="Timestamp indicating when the context was delivered."
    )


class ContextResponse(BaseModel):
    """
    Response schema for POST /v1/context acknowledging the push status.
    """
    model_config = ConfigDict(extra="ignore")

    accepted: bool = Field(
        ...,
        description="Whether the context update was accepted and saved."
    )
    ack_id: str | None = Field(
        None,
        description="The confirmation acknowledgment ID."
    )
    stored_at: datetime | None = Field(
        None,
        description="Timestamp when the context was stored."
    )
    reason: str | None = Field(
        None,
        description="Failure reason if the context was rejected."
    )
    current_version: int | None = Field(
        None,
        description="The version currently stored in case of conflicts (409)."
    )


class TickRequest(BaseModel):
    """
    Payload schema for periodic tick events via POST /v1/tick.
    """
    model_config = ConfigDict(extra="ignore")

    now: datetime = Field(
        ...,
        description="The current simulated timestamp."
    )
    available_triggers: list[str] = Field(
        ...,
        description="List of trigger IDs that the judge considers active at this tick."
    )


class ReplyRequest(BaseModel):
    """
    Payload schema for replies from simulated merchants or customers via POST /v1/reply.
    """
    model_config = ConfigDict(extra="ignore")

    conversation_id: str = Field(
        ...,
        description="The unique identifier for the conversation thread."
    )
    merchant_id: str = Field(
        ...,
        description="The identifier of the merchant involved."
    )
    customer_id: str | None = Field(
        ...,
        description="The identifier of the customer involved, if customer-scoped."
    )
    from_role: Literal["merchant", "customer"] = Field(
        ...,
        description="The role of the sender of this message."
    )
    message: str = Field(
        ...,
        description="The text content of the message received."
    )
    received_at: datetime = Field(
        ...,
        description="The timestamp when the reply was received."
    )
    turn_number: int = Field(
        ...,
        description="The sequential turn number of the conversation."
    )


class HealthResponse(BaseModel):
    """
    Response schema for GET /v1/healthz liveness checks.
    """
    model_config = ConfigDict(extra="ignore")

    status: str = Field(
        ...,
        description="Liveness status of the bot. Typically 'ok'."
    )
    uptime_seconds: int = Field(
        ...,
        description="Number of seconds the bot has been running."
    )
    contexts_loaded: dict[str, int] = Field(
        ...,
        description="Count of loaded contexts mapped by scope ('category', 'merchant', 'customer', 'trigger')."
    )


class MetadataResponse(BaseModel):
    """
    Response schema for GET /v1/metadata identifying the bot and team.
    """
    model_config = ConfigDict(extra="ignore")

    team_name: str = Field(
        ...,
        description="Name of the candidate team."
    )
    team_members: list[str] = Field(
        ...,
        description="Names of all team members."
    )
    model: str = Field(
        ...,
        description="The LLM model name used for message composition."
    )
    approach: str = Field(
        ...,
        description="High-level description of the bot's architecture and approach."
    )
    contact_email: str = Field(
        ...,
        description="Email address to contact the team."
    )
    version: str = Field(
        ...,
        description="Version string of the bot."
    )
    submitted_at: datetime = Field(
        ...,
        description="Timestamp indicating when the bot version was submitted."
    )


class VeraAction(BaseModel):
    """
    Represents a single message action to be dispatched by the engine.
    """
    model_config = ConfigDict(extra="ignore")

    conversation_id: str = Field(
        ...,
        description="The unique identifier for the conversation thread."
    )
    merchant_id: str = Field(
        ...,
        description="The identifier of the target merchant."
    )
    customer_id: str | None = Field(
        ...,
        description="The identifier of the target customer, if customer-scoped."
    )
    send_as: Literal[
        "vera",
        "merchant_on_behalf"
    ] = Field(
        ...,
        description="Identity used to send the message."
    )
    trigger_id: str = Field(
        ...,
        description="The ID of the trigger that initiated this action."
    )
    template_name: str = Field(
        ...,
        description="The name of the WhatsApp template to use."
    )
    template_params: list[Any] = Field(
        ...,
        description="Positional parameters to populate the template."
    )
    body: str = Field(
        ...,
        description="The fully composed text body of the message."
    )
    cta: Literal[
    "open_ended",
    "binary_yes_no",
    "binary_confirm_cancel",
    "multi_choice_slot",
    "none"
] = Field(
    ...,
    description="Call-To-Action type."
)
    suppression_key: str = Field(
        ...,
        description="The deduplication key used to suppress duplicate ticks."
    )
    rationale: str = Field(
        ...,
        description="The reasoning behind selecting and composing this action."
    )


class TickResponse(BaseModel):
    """
    Response schema for POST /v1/tick containing actions to dispatch.
    """
    model_config = ConfigDict(extra="ignore")

    actions: list[VeraAction] = Field(
        ...,
        description="List of message actions to execute."
    )


class ReplyResponse(BaseModel):
    """
    Response schema for POST /v1/reply indicating next steps for the conversation thread.
    """
    model_config = ConfigDict(extra="ignore")

    action: Literal[
    "send",
    "wait",
    "end"
] = Field(
    ...,
    description="Next action for the conversation."
)   
    body: str | None = Field(
        None,
        description="Fully composed text body of the follow-up message if action is 'send'."
    )
    cta: Literal[
    "open_ended",
    "binary_yes_no",
    "binary_confirm_cancel",
    "multi_choice_slot",
    "none"
] | None = Field(
    None,
    description="CTA for follow-up message."
)
    wait_seconds: int | None = Field(
        None,
        description="Wait time in seconds if action is 'wait'."
    )
    rationale: str = Field(
        ...,
        description="The reasoning behind selecting this follow-up action."
    )


class ConversationState(BaseModel):
    model_config = ConfigDict(extra="ignore")

    conversation_id: str
    merchant_id: str
    customer_id: str | None = None
    last_message: str = ""
    turn_number: int = 0
    suppressed: bool = False


class StoredContext(BaseModel):
    model_config = ConfigDict(extra="ignore")

    version: int
    payload: dict[str, Any]
    stored_at: datetime = Field(
    default_factory=lambda: datetime.now(UTC)
)