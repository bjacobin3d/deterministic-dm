"""
Provider-agnostic LLM client with OpenAI and Groq implementations.

Abstracts LLM communication behind a consistent interface that supports
structured outputs via JSON schema.
"""

import json
from abc import ABC, abstractmethod
from typing import Any, TypeVar

import structlog
from openai import AsyncOpenAI
from pydantic import BaseModel

from apps.api.config import get_settings

logger = structlog.get_logger()

T = TypeVar("T", bound=BaseModel)

GROQ_BASE_URL = "https://api.groq.com/openai/v1"


class Message(BaseModel):
    """A single message in a conversation."""

    role: str
    content: str


class LLMClient(ABC):
    """
    Abstract base class for LLM providers.
    
    Implementations must support structured outputs using Pydantic models
    for type-safe communication with the LLM.
    """

    @abstractmethod
    async def completion(
        self,
        messages: list[Message],
        max_tokens: int = 1000,
    ) -> str:
        """
        Generate a text completion.
        
        Args:
            messages: Conversation history.
            max_tokens: Maximum tokens in response.
            
        Returns:
            Generated text response.
        """
        pass

    @abstractmethod
    async def structured_completion(
        self,
        messages: list[Message],
        response_schema: type[T],
        max_tokens: int = 1000,
    ) -> T:
        """
        Generate a structured completion conforming to a Pydantic model.
        
        Args:
            messages: Conversation history.
            response_schema: Pydantic model class for response structure.
            max_tokens: Maximum tokens in response.
            
        Returns:
            Parsed response as the specified Pydantic model.
        """
        pass


class OpenAIClient(LLMClient):
    """
    OpenAI API implementation of the LLM client.
    
    Uses the OpenAI Python SDK with support for structured outputs
    via the response_format parameter.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        """
        Initialize the OpenAI client.
        
        Args:
            api_key: OpenAI API key (defaults to settings).
            model: Model to use (defaults to settings).
        """
        settings = get_settings()
        self._client = AsyncOpenAI(api_key=api_key or settings.openai_api_key)
        self._model = model or settings.openai_model

    async def completion(
        self,
        messages: list[Message],
        max_tokens: int = 1000,
    ) -> str:
        """Generate a text completion."""
        logger.debug(
            "openai_completion_request",
            model=self._model,
            message_count=len(messages),
        )

        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": m.role, "content": m.content} for m in messages],
            max_tokens=max_tokens,
        )

        content = response.choices[0].message.content or ""
        
        logger.debug(
            "openai_completion_response",
            model=self._model,
            tokens_used=response.usage.total_tokens if response.usage else None,
        )

        return content

    async def structured_completion(
        self,
        messages: list[Message],
        response_schema: type[T],
        max_tokens: int = 1000,
    ) -> T:
        """Generate a structured completion conforming to a Pydantic model."""
        logger.debug(
            "openai_structured_request",
            model=self._model,
            schema=response_schema.__name__,
        )

        response = await self._client.beta.chat.completions.parse(
            model=self._model,
            messages=[{"role": m.role, "content": m.content} for m in messages],
            response_format=response_schema,
            max_tokens=max_tokens,
        )

        parsed = response.choices[0].message.parsed
        
        if parsed is None:
            logger.error(
                "openai_structured_parse_failed",
                refusal=response.choices[0].message.refusal,
            )
            raise ValueError(
                f"Failed to parse structured response: {response.choices[0].message.refusal}"
            )

        logger.debug(
            "openai_structured_response",
            model=self._model,
            tokens_used=response.usage.total_tokens if response.usage else None,
        )

        return parsed


class GroqClient(LLMClient):
    """
    Groq API implementation of the LLM client.
    
    Uses the OpenAI-compatible API with Groq's base URL.
    Groq doesn't support native structured outputs, so we use JSON mode
    with schema in the prompt.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        """
        Initialize the Groq client.
        
        Args:
            api_key: Groq API key (defaults to settings).
            model: Model to use (defaults to llama-3.1-8b-instant).
        """
        settings = get_settings()
        self._client = AsyncOpenAI(
            api_key=api_key or settings.groq_api_key,
            base_url=GROQ_BASE_URL,
        )
        self._model = model or settings.groq_model

    async def completion(
        self,
        messages: list[Message],
        max_tokens: int = 1000,
    ) -> str:
        """Generate a text completion."""
        logger.debug(
            "groq_completion_request",
            model=self._model,
            message_count=len(messages),
        )

        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": m.role, "content": m.content} for m in messages],
            max_tokens=max_tokens,
        )

        content = response.choices[0].message.content or ""
        
        logger.debug(
            "groq_completion_response",
            model=self._model,
            tokens_used=response.usage.total_tokens if response.usage else None,
        )

        return content

    async def structured_completion(
        self,
        messages: list[Message],
        response_schema: type[T],
        max_tokens: int = 1000,
    ) -> T:
        """
        Generate a structured completion conforming to a Pydantic model.
        
        Since Groq doesn't support native structured outputs, we inject
        the JSON schema into the system prompt and use JSON mode.
        """
        logger.debug(
            "groq_structured_request",
            model=self._model,
            schema=response_schema.__name__,
        )

        schema_json = json.dumps(response_schema.model_json_schema(), indent=2)
        
        enhanced_messages = list(messages)
        if enhanced_messages and enhanced_messages[0].role == "system":
            enhanced_messages[0] = Message(
                role="system",
                content=f"{enhanced_messages[0].content}\n\nYou MUST respond with valid JSON matching this schema:\n```json\n{schema_json}\n```\n\nRespond ONLY with the JSON object, no additional text.",
            )
        else:
            enhanced_messages.insert(0, Message(
                role="system",
                content=f"You MUST respond with valid JSON matching this schema:\n```json\n{schema_json}\n```\n\nRespond ONLY with the JSON object, no additional text.",
            ))

        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": m.role, "content": m.content} for m in enhanced_messages],
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content or "{}"
        
        try:
            parsed_json = json.loads(content)
            result = response_schema.model_validate(parsed_json)
        except (json.JSONDecodeError, ValueError) as e:
            logger.error(
                "groq_structured_parse_failed",
                error=str(e),
                content=content[:500],
            )
            raise ValueError(f"Failed to parse Groq response as {response_schema.__name__}: {e}")

        logger.debug(
            "groq_structured_response",
            model=self._model,
            tokens_used=response.usage.total_tokens if response.usage else None,
        )

        return result


class MockLLMClient(LLMClient):
    """
    Mock LLM client for testing without API calls.
    
    Returns predictable responses based on input patterns.
    """

    def __init__(self, default_response: str = "Mock response") -> None:
        self._default_response = default_response
        self._structured_responses: dict[str, Any] = {}

    def set_structured_response(
        self,
        schema_name: str,
        response: BaseModel,
    ) -> None:
        """Set a canned response for a specific schema."""
        self._structured_responses[schema_name] = response

    async def completion(
        self,
        messages: list[Message],
        max_tokens: int = 1000,
    ) -> str:
        """Return mock text completion."""
        return self._default_response

    async def structured_completion(
        self,
        messages: list[Message],
        response_schema: type[T],
        max_tokens: int = 1000,
    ) -> T:
        """Return mock structured completion."""
        schema_name = response_schema.__name__
        
        if schema_name in self._structured_responses:
            return self._structured_responses[schema_name]
        
        if schema_name == "PlanIntent":
            from apps.api.llm.schemas import PlanIntent, ActionType, RiskLevel
            user_msg = next((m.content for m in messages if m.role == "user"), "")
            
            action_type = ActionType.WAIT
            target = None
            
            lower = user_msg.lower()
            if "search" in lower or "look" in lower:
                action_type = ActionType.SEARCH
            elif "move" in lower or "go" in lower or "walk" in lower:
                action_type = ActionType.MOVE
                if "hatch" in lower:
                    target = "inland_hatch"
                elif "tower" in lower:
                    target = "radio_tower"
                elif "beach" in lower:
                    target = "beach_wreck"
            elif "talk" in lower or "speak" in lower:
                action_type = ActionType.TALK
                if "mara" in lower:
                    target = "mara"
                elif "len" in lower:
                    target = "len"
            elif "examine" in lower or "inspect" in lower:
                action_type = ActionType.EXAMINE
            elif "wait" in lower:
                action_type = ActionType.WAIT
            
            return PlanIntent(
                player_intent=user_msg[:100] if user_msg else "Player action",
                action_type=action_type,
                target=target,
                approach="cautious",
                risk_level=RiskLevel.LOW,
            )  # type: ignore
        
        return response_schema()
