"""Pydantic models for API requests."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """A single chat message."""

    role: Literal["system", "user", "assistant", "function"]
    content: str
    name: str | None = None
    function_call: dict[str, Any] | None = None


class ChatCompletionRequest(BaseModel):
    """Request model for chat completions endpoint."""

    model: str = Field(..., description="The model to use for completion")
    messages: list[ChatMessage] = Field(..., description="List of chat messages")
    temperature: float | None = Field(
        default=1.0, ge=0.0, le=2.0, description="Sampling temperature"
    )
    top_p: float | None = Field(
        default=1.0, ge=0.0, le=1.0, description="Nucleus sampling parameter"
    )
    n: int | None = Field(default=1, ge=1, le=10, description="Number of completions")
    stream: bool = Field(default=False, description="Enable streaming responses")
    stop: str | list[str] | None = Field(
        default=None, description="Stop sequences"
    )
    max_tokens: int | None = Field(
        default=None, ge=1, description="Maximum tokens to generate"
    )
    presence_penalty: float | None = Field(
        default=0.0, ge=-2.0, le=2.0, description="Presence penalty"
    )
    frequency_penalty: float | None = Field(
        default=0.0, ge=-2.0, le=2.0, description="Frequency penalty"
    )
    user: str | None = Field(default=None, description="User identifier")

    # Gateway-specific fields
    metadata: dict[str, Any] | None = Field(
        default=None, description="Custom metadata for tracking"
    )


class CompletionRequest(BaseModel):
    """Request model for text completions endpoint."""

    model: str = Field(..., description="The model to use for completion")
    prompt: str | list[str] = Field(..., description="The prompt(s) to complete")
    temperature: float | None = Field(
        default=1.0, ge=0.0, le=2.0, description="Sampling temperature"
    )
    max_tokens: int | None = Field(
        default=16, ge=1, description="Maximum tokens to generate"
    )
    top_p: float | None = Field(
        default=1.0, ge=0.0, le=1.0, description="Nucleus sampling parameter"
    )
    n: int | None = Field(default=1, ge=1, le=10, description="Number of completions")
    stream: bool = Field(default=False, description="Enable streaming responses")
    stop: str | list[str] | None = Field(
        default=None, description="Stop sequences"
    )
    user: str | None = Field(default=None, description="User identifier")


class EmbeddingRequest(BaseModel):
    """Request model for embeddings endpoint."""

    model: str = Field(..., description="The model to use for embeddings")
    input: str | list[str] = Field(..., description="Input text to embed")
    user: str | None = Field(default=None, description="User identifier")
    encoding_format: Literal["float", "base64"] = Field(
        default="float", description="Encoding format for embeddings"
    )


class CreateAPIKeyRequest(BaseModel):
    """Request model for creating API keys."""

    name: str = Field(..., description="Name/description for the API key")
    team_id: str | None = Field(default=None, description="Associated team ID")
    rate_limit_rpm: int | None = Field(
        default=None, description="Requests per minute limit"
    )
    rate_limit_tpm: int | None = Field(
        default=None, description="Tokens per minute limit"
    )
    budget_limit: float | None = Field(
        default=None, description="Monthly budget limit in USD"
    )
    expires_at: str | None = Field(
        default=None, description="Expiration date (ISO format)"
    )
    scopes: list[str] | None = Field(
        default=None, description="Allowed scopes/permissions"
    )
