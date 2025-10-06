"""Embeddings endpoint."""

import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import verify_api_key
from app.middleware.rate_limit import get_rate_limiter
from app.models.database import APIKey
from app.models.requests import EmbeddingRequest
from app.models.responses import EmbeddingData, EmbeddingResponse, ErrorResponse, Usage
from app.services import llm_service

router = APIRouter()


@router.post(
    "/embeddings",
    response_model=EmbeddingResponse,
    summary="Create Embeddings",
    description="""
    Create vector embeddings from text using various embedding models.

    **Use Cases**:
    - Semantic search
    - Text similarity comparison
    - Clustering and classification
    - Recommendation systems

    **Example Request**:
    ```json
    {
      "model": "text-embedding-ada-002",
      "input": "The quick brown fox jumps over the lazy dog"
    }
    ```

    **Batch Processing**: You can embed multiple texts in one request by passing an array:
    ```json
    {
      "model": "text-embedding-ada-002",
      "input": ["First text", "Second text", "Third text"]
    }
    ```
    """,
    responses={
        200: {
            "description": "Successful response",
            "content": {
                "application/json": {
                    "example": {
                        "object": "list",
                        "data": [{
                            "object": "embedding",
                            "embedding": [-0.006, -0.005, 0.012, -0.019],
                            "index": 0
                        }],
                        "model": "text-embedding-ada-002",
                        "usage": {
                            "prompt_tokens": 10,
                            "completion_tokens": 0,
                            "total_tokens": 10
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
    tags=["Embeddings"],
)
async def create_embedding(
    request: EmbeddingRequest,
    api_key: APIKey = Depends(verify_api_key),
):
    """
    Create embeddings for the input text.

    This endpoint is OpenAI-compatible and supports multiple embedding providers
    through LiteLLM.
    """
    try:
        # Estimate tokens for rate limiting (rough estimate: 1 token ≈ 4 chars)
        if isinstance(request.input, str):
            estimated_tokens = len(request.input) // 4
        else:
            estimated_tokens = sum(len(text) // 4 for text in request.input)

        # Check rate limits
        rate_limiter = await get_rate_limiter()
        await rate_limiter.check_rate_limit(api_key, tokens=estimated_tokens)

        # Call LLM service
        llm_response = await llm_service.create_embedding(
            model=request.model,
            input=request.input,
            user=request.user,
        )

        # Convert LiteLLM response to our response model
        embeddings = []
        for idx, item in enumerate(llm_response.get("data", [])):
            embeddings.append(
                EmbeddingData(
                    embedding=item.get("embedding", []),
                    index=idx,
                )
            )

        usage_data = llm_response.get("usage", {})
        usage = Usage(
            prompt_tokens=usage_data.get("prompt_tokens", 0),
            completion_tokens=usage_data.get("completion_tokens", 0),
            total_tokens=usage_data.get("total_tokens", 0),
        )

        # TODO: Track usage
        # await track_usage(api_key, llm_response)

        response = EmbeddingResponse(
            data=embeddings,
            model=llm_response.get("model", request.model),
            usage=usage,
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in embeddings: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "message": f"Failed to create embeddings: {str(e)}",
                    "type": "internal_server_error",
                    "code": "embedding_error",
                }
            },
        )
