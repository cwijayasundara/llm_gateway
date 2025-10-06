"""LLM service wrapper for LiteLLM SDK."""

import time
from typing import Any

from litellm import acompletion, aembedding
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core import get_settings

settings = get_settings()


class LLMService:
    """Wrapper service for LiteLLM SDK with retry logic and error handling."""

    def __init__(self):
        """Initialize LLM service."""
        self.settings = settings

    @retry(
        retry=retry_if_exception_type((TimeoutError, ConnectionError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def chat_completion(
        self,
        model: str,
        messages: list[dict[str, Any]],
        **kwargs: Any,
    ) -> dict[str, Any]:
        """
        Create a chat completion using LiteLLM.

        Args:
            model: The model to use (e.g., "gpt-4", "claude-3-opus", etc.)
            messages: List of chat messages
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            Chat completion response

        Raises:
            Exception: If the LLM API call fails after retries
        """
        try:
            # Set provider-specific API keys from settings if available
            api_kwargs = self._get_provider_credentials(model)
            api_kwargs.update(kwargs)

            # Call LiteLLM's async completion
            response = await acompletion(
                model=model,
                messages=messages,
                **api_kwargs,
            )

            # Convert to dict for easier handling
            return response.model_dump() if hasattr(response, "model_dump") else dict(response)

        except Exception as e:
            # Log error and re-raise
            print(f"LLM completion error: {str(e)}")
            raise

    @retry(
        retry=retry_if_exception_type((TimeoutError, ConnectionError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def text_completion(
        self,
        model: str,
        prompt: str | list[str],
        **kwargs: Any,
    ) -> dict[str, Any]:
        """
        Create a text completion using LiteLLM.

        Args:
            model: The model to use
            prompt: The prompt(s) to complete
            **kwargs: Additional parameters

        Returns:
            Text completion response
        """
        try:
            api_kwargs = self._get_provider_credentials(model)
            api_kwargs.update(kwargs)

            # Convert prompt to messages format for LiteLLM
            if isinstance(prompt, str):
                messages = [{"role": "user", "content": prompt}]
            else:
                messages = [{"role": "user", "content": p} for p in prompt]

            response = await acompletion(
                model=model,
                messages=messages,
                **api_kwargs,
            )

            return response.model_dump() if hasattr(response, "model_dump") else dict(response)

        except Exception as e:
            print(f"LLM text completion error: {str(e)}")
            raise

    @retry(
        retry=retry_if_exception_type((TimeoutError, ConnectionError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def create_embedding(
        self,
        model: str,
        input: str | list[str],
        **kwargs: Any,
    ) -> dict[str, Any]:
        """
        Create embeddings using LiteLLM.

        Args:
            model: The embedding model to use
            input: Text to embed
            **kwargs: Additional parameters

        Returns:
            Embedding response
        """
        try:
            api_kwargs = self._get_provider_credentials(model)
            api_kwargs.update(kwargs)

            response = await aembedding(
                model=model,
                input=input,
                **api_kwargs,
            )

            return response.model_dump() if hasattr(response, "model_dump") else dict(response)

        except Exception as e:
            print(f"LLM embedding error: {str(e)}")
            raise

    async def list_models(self) -> list[dict[str, Any]]:
        """
        List available models.

        Returns:
            List of available models with metadata
        """
        # TODO: Implement dynamic model listing from providers
        # For now, return a static list of common models
        models = [
            # OpenAI models
            {
                "id": "gpt-4",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "openai",
            },
            {
                "id": "gpt-4o-mini",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "openai",
            },
            {
                "id": "gpt-3.5-turbo",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "openai",
            },
            # Anthropic models
            {
                "id": "claude-3-opus-20240229",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "anthropic",
            },
            {
                "id": "claude-3-sonnet-20240229",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "anthropic",
            },
            {
                "id": "claude-3-haiku-20240307",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "anthropic",
            },
            # Google Gemini models (latest)
            {
                "id": "gemini/gemini-2.5-pro",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "google",
            },
            {
                "id": "gemini/gemini-2.5-flash",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "google",
            },
            {
                "id": "gemini/gemini-2.5-flash-lite",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "google",
            },
            {
                "id": "gemini/gemini-1.5-pro",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "google",
            },
            {
                "id": "gemini/gemini-1.5-flash",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "google",
            },
            {
                "id": "gemini/gemini-pro",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "google",
            },
        ]
        return models

    def _get_provider_credentials(self, model: str) -> dict[str, Any]:
        """
        Get provider-specific credentials based on model.

        Args:
            model: The model name

        Returns:
            Dictionary with provider credentials
        """
        credentials = {}

        # OpenAI models
        if any(x in model.lower() for x in ["gpt", "openai"]):
            if self.settings.openai_api_key:
                credentials["api_key"] = self.settings.openai_api_key

        # Anthropic models
        elif any(x in model.lower() for x in ["claude", "anthropic"]):
            if self.settings.anthropic_api_key:
                credentials["api_key"] = self.settings.anthropic_api_key

        # Google Gemini models
        elif "gemini" in model.lower():
            if self.settings.google_api_key:
                credentials["api_key"] = self.settings.google_api_key

        # AWS Bedrock models
        elif "bedrock" in model.lower():
            if self.settings.aws_access_key_id and self.settings.aws_secret_access_key:
                credentials["aws_access_key_id"] = self.settings.aws_access_key_id
                credentials["aws_secret_access_key"] = self.settings.aws_secret_access_key
                credentials["aws_region_name"] = self.settings.aws_region_name

        return credentials


# Global LLM service instance
llm_service = LLMService()
