"""Chat completion endpoints."""

import json
import time
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_api_key
from app.db import get_db
from app.middleware.rate_limit import get_rate_limiter
from app.models.database import APIKey
from app.models.requests import ChatCompletionRequest
from app.models.responses import (
    ChatCompletionChoice,
    ChatCompletionResponse,
    ErrorResponse,
    Usage,
)
from app.services import llm_service
from app.services.usage_tracker import usage_tracker

router = APIRouter()


async def stream_chat_completion(
    model: str,
    messages: list[dict],
    llm_kwargs: dict,
    api_key: APIKey,
    db: AsyncSession,
) -> AsyncGenerator[str, None]:
    """
    Stream chat completion chunks.

    Args:
        model: Model name
        messages: Chat messages
        llm_kwargs: Additional LLM parameters
        api_key: API key for tracking
        db: Database session

    Yields:
        Server-sent event formatted strings
    """
    try:
        # Add stream=True to kwargs
        llm_kwargs["stream"] = True

        # Track metrics
        start_time = time.time()
        prompt_tokens = 0
        completion_tokens = 0

        # Call LiteLLM streaming
        response = await llm_service.chat_completion(
            model=model,
            messages=messages,
            **llm_kwargs,
        )

        # Stream chunks
        async for chunk in response:
            # Extract chunk data
            chunk_dict = chunk.model_dump() if hasattr(chunk, "model_dump") else dict(chunk)

            # Track token usage from chunks
            if "usage" in chunk_dict:
                usage = chunk_dict["usage"]
                prompt_tokens = usage.get("prompt_tokens", prompt_tokens)
                completion_tokens = usage.get("completion_tokens", completion_tokens)

            # Format as SSE
            yield f"data: {json.dumps(chunk_dict)}\n\n"

        # Send [DONE] marker
        yield "data: [DONE]\n\n"

        # Track usage after streaming completes
        latency_ms = (time.time() - start_time) * 1000
        await usage_tracker.track_request(
            db=db,
            api_key_id=api_key.id,
            user_id=api_key.user_id,
            team_id=api_key.team_id,
            endpoint="/v1/chat/completions",
            method="POST",
            model=model,
            provider=None,  # Extract from model if needed
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            status_code=200,
            latency_ms=latency_ms,
        )

    except Exception as e:
        error_data = {
            "error": {
                "message": str(e),
                "type": "stream_error",
                "code": "streaming_failed",
            }
        }
        yield f"data: {json.dumps(error_data)}\n\n"


@router.post(
    "/chat/completions",
    response_model=ChatCompletionResponse,
    summary="Create Chat Completion",
    description="""
    Create a chat completion using various LLM providers (OpenAI, Anthropic, Google, etc.).

    **OpenAI Compatible**: This endpoint follows the OpenAI API format and can be used as a drop-in replacement.

    **Supported Features**:
    - Multi-turn conversations with message history
    - System messages for behavior control
    - Temperature and other sampling parameters
    - Streaming responses via Server-Sent Events
    - Token usage tracking
    - Cost calculation

    **Example Request**:
    ```json
    {
      "model": "gpt-4",
      "messages": [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "What is the capital of France?"}
      ],
      "temperature": 0.7,
      "max_tokens": 100
    }
    ```

    **Streaming**: Set `stream: true` to receive responses as Server-Sent Events.
    """,
    responses={
        200: {
            "description": "Successful response",
            "content": {
                "application/json": {
                    "example": {
                        "id": "chatcmpl-abc123",
                        "object": "chat.completion",
                        "created": 1728216000,
                        "model": "gpt-4",
                        "choices": [{
                            "index": 0,
                            "message": {
                                "role": "assistant",
                                "content": "The capital of France is Paris."
                            },
                            "finish_reason": "stop"
                        }],
                        "usage": {
                            "prompt_tokens": 20,
                            "completion_tokens": 8,
                            "total_tokens": 28
                        }
                    }
                }
            }
        },
        400: {"model": ErrorResponse, "description": "Bad Request - Invalid parameters"},
        401: {"model": ErrorResponse, "description": "Unauthorized - Invalid or missing API key"},
        429: {"model": ErrorResponse, "description": "Too Many Requests - Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"},
    },
    tags=["Chat Completions"],
)
async def create_chat_completion(
    request: ChatCompletionRequest,
    api_key: APIKey = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a chat completion using the specified model.

    This endpoint is OpenAI-compatible and supports multiple LLM providers
    through LiteLLM. Supports both streaming and non-streaming responses.
    """
    try:
        start_time = time.time()

        # Convert Pydantic messages to dict format for LiteLLM
        messages = [msg.model_dump() for msg in request.messages]

        # Estimate tokens for rate limiting (rough estimate)
        estimated_tokens = sum(len(msg.get("content", "")) // 4 for msg in messages)

        # Check rate limits
        rate_limiter = await get_rate_limiter()
        await rate_limiter.check_rate_limit(api_key, tokens=estimated_tokens)

        # Prepare kwargs for LiteLLM
        llm_kwargs = {}
        if request.temperature is not None:
            llm_kwargs["temperature"] = request.temperature
        if request.top_p is not None:
            llm_kwargs["top_p"] = request.top_p
        if request.max_tokens is not None:
            llm_kwargs["max_tokens"] = request.max_tokens
        if request.n is not None:
            llm_kwargs["n"] = request.n
        if request.stop is not None:
            llm_kwargs["stop"] = request.stop
        if request.presence_penalty is not None:
            llm_kwargs["presence_penalty"] = request.presence_penalty
        if request.frequency_penalty is not None:
            llm_kwargs["frequency_penalty"] = request.frequency_penalty
        if request.user is not None:
            llm_kwargs["user"] = request.user

        # Handle streaming
        if request.stream:
            return StreamingResponse(
                stream_chat_completion(
                    model=request.model,
                    messages=messages,
                    llm_kwargs=llm_kwargs,
                    api_key=api_key,
                    db=db,
                ),
                media_type="text/event-stream",
            )

        # Call LLM service (non-streaming)
        llm_response = await llm_service.chat_completion(
            model=request.model,
            messages=messages,
            **llm_kwargs,
        )

        # Track usage and costs
        latency_ms = (time.time() - start_time) * 1000
        usage_data = llm_response.get("usage", {})

        await usage_tracker.track_request(
            db=db,
            api_key_id=api_key.id,
            user_id=api_key.user_id,
            team_id=api_key.team_id,
            endpoint="/v1/chat/completions",
            method="POST",
            model=request.model,
            provider=None,  # Extract from model if needed
            prompt_tokens=usage_data.get("prompt_tokens", 0),
            completion_tokens=usage_data.get("completion_tokens", 0),
            status_code=200,
            latency_ms=latency_ms,
            request_metadata=request.metadata,
        )

        # Convert LiteLLM response to our response model
        choices = [
            ChatCompletionChoice(
                index=choice.get("index", 0),
                message=choice.get("message", {}),
                finish_reason=choice.get("finish_reason"),
            )
            for choice in llm_response.get("choices", [])
        ]

        usage = Usage(
            prompt_tokens=usage_data.get("prompt_tokens", 0),
            completion_tokens=usage_data.get("completion_tokens", 0),
            total_tokens=usage_data.get("total_tokens", 0),
        ) if usage_data else None

        response = ChatCompletionResponse(
            id=llm_response.get("id", f"chatcmpl-{uuid.uuid4().hex[:24]}"),
            created=llm_response.get("created", int(time.time())),
            model=llm_response.get("model", request.model),
            choices=choices,
            usage=usage,
            system_fingerprint=llm_response.get("system_fingerprint"),
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        # Log the error
        print(f"Error in chat completion: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "message": f"Failed to create chat completion: {str(e)}",
                    "type": "internal_server_error",
                    "code": "completion_error",
                }
            },
        )
