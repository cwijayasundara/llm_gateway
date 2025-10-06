"""Models endpoint."""

from fastapi import APIRouter

from app.models.responses import ListModelsResponse, ModelInfo
from app.services import llm_service

router = APIRouter()


@router.get(
    "/models",
    response_model=ListModelsResponse,
    summary="List Available Models",
    description="""
    List all LLM models available through the gateway.

    **Supported Providers**:
    - OpenAI (GPT-4, GPT-3.5-Turbo, etc.)
    - Anthropic (Claude 3 family)
    - Google (Gemini)
    - And many more via LiteLLM

    **Example Response**:
    ```json
    {
      "object": "list",
      "data": [
        {
          "id": "gpt-4",
          "object": "model",
          "created": 1728216000,
          "owned_by": "openai"
        }
      ]
    }
    ```
    """,
    tags=["Models"],
)
async def list_models(
    # TODO: Add authentication dependency
    # api_key: str = Depends(verify_api_key),
):
    """
    List available models.

    Returns a list of all models available through the gateway.
    """
    models = await llm_service.list_models()

    return ListModelsResponse(
        object="list",
        data=[ModelInfo(**model) for model in models],
    )


@router.get("/models/{model_id}", response_model=ModelInfo)
async def get_model(
    model_id: str,
    # TODO: Add authentication dependency
    # api_key: str = Depends(verify_api_key),
):
    """
    Retrieve a specific model.

    Returns information about a specific model.
    """
    models = await llm_service.list_models()

    for model in models:
        if model["id"] == model_id:
            return ModelInfo(**model)

    from fastapi import HTTPException, status

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"error": {"message": f"Model '{model_id}' not found"}},
    )
