"""Pydantic models for API responses."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class Usage(BaseModel):
    """Token usage information."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatCompletionChoice(BaseModel):
    """A single chat completion choice."""

    index: int
    message: dict[str, Any]
    finish_reason: str | None = None


class ChatCompletionResponse(BaseModel):
    """Response model for chat completions."""

    id: str
    object: Literal["chat.completion"] = "chat.completion"
    created: int
    model: str
    choices: list[ChatCompletionChoice]
    usage: Usage | None = None
    system_fingerprint: str | None = None


class CompletionChoice(BaseModel):
    """A single text completion choice."""

    text: str
    index: int
    logprobs: dict[str, Any] | None = None
    finish_reason: str | None = None


class CompletionResponse(BaseModel):
    """Response model for text completions."""

    id: str
    object: Literal["text_completion"] = "text_completion"
    created: int
    model: str
    choices: list[CompletionChoice]
    usage: Usage | None = None


class EmbeddingData(BaseModel):
    """A single embedding."""

    object: Literal["embedding"] = "embedding"
    embedding: list[float]
    index: int


class EmbeddingResponse(BaseModel):
    """Response model for embeddings."""

    object: Literal["list"] = "list"
    data: list[EmbeddingData]
    model: str
    usage: Usage


class ModelInfo(BaseModel):
    """Information about a model."""

    id: str
    object: Literal["model"] = "model"
    created: int | None = None
    owned_by: str


class ListModelsResponse(BaseModel):
    """Response model for listing models."""

    object: Literal["list"] = "list"
    data: list[ModelInfo]


class ErrorResponse(BaseModel):
    """Error response model."""

    error: dict[str, Any] = Field(
        ...,
        description="Error details",
        examples=[
            {
                "message": "Invalid API key",
                "type": "authentication_error",
                "code": "invalid_api_key",
            }
        ],
    )


class HealthResponse(BaseModel):
    """Health check response."""

    status: Literal["healthy", "unhealthy"]
    version: str
    timestamp: str
    services: dict[str, str] = Field(
        default_factory=dict, description="Status of dependent services"
    )


class APIKeyResponse(BaseModel):
    """Response model for API key creation."""

    id: str
    key: str = Field(..., description="The actual API key (only shown once)")
    name: str
    team_id: str | None = None
    rate_limit_rpm: int | None = None
    rate_limit_tpm: int | None = None
    budget_limit: float | None = None
    created_at: str
    expires_at: str | None = None
    scopes: list[str] | None = None


class UsageStats(BaseModel):
    """Usage statistics response."""

    total_requests: int
    total_tokens: int
    total_cost: float
    period_start: str
    period_end: str
    breakdown_by_model: dict[str, dict[str, Any]] = Field(default_factory=dict)
    breakdown_by_user: dict[str, dict[str, Any]] = Field(default_factory=dict)
