"""Multi-provider AI service supporting Anthropic, OpenAI, and Google."""
import structlog
from typing import Dict, Any, List, Optional, AsyncGenerator, Tuple
from anthropic import AsyncAnthropic
import openai
import google.generativeai as genai

from ..config import settings

logger = structlog.get_logger()


class TokenUsageInfo:
    """Container for token usage information."""
    def __init__(self, input_tokens: int, output_tokens: int):
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.total_tokens = input_tokens + output_tokens


class AIProvider:
    """Abstract interface for AI providers."""

    def __init__(self):
        self._anthropic_client: Optional[AsyncAnthropic] = None
        self._openai_client: Optional[openai.AsyncOpenAI] = None
        self._google_configured = False

    @property
    def anthropic_client(self) -> AsyncAnthropic:
        """Get or create Anthropic client."""
        if self._anthropic_client is None:
            self._anthropic_client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        return self._anthropic_client

    @property
    def openai_client(self) -> openai.AsyncOpenAI:
        """Get or create OpenAI client."""
        if self._openai_client is None:
            self._openai_client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        return self._openai_client

    def _configure_google(self):
        """Configure Google Generative AI."""
        if not self._google_configured and settings.google_api_key:
            genai.configure(api_key=settings.google_api_key)
            self._google_configured = True

    def get_provider_for_model(self, model: str) -> str:
        """Determine which provider to use for a given model."""
        if model.startswith('claude'):
            return 'anthropic'
        elif model.startswith('gpt'):
            return 'openai'
        elif model.startswith('gemini'):
            return 'google'
        else:
            return 'anthropic'  # Default to Anthropic

    async def create_message(
        self,
        model: str,
        max_tokens: int,
        system: str,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[Any, TokenUsageInfo]:
        """Create a message using the appropriate provider.

        Returns:
            Tuple of (response, token_usage_info)
        """
        provider = self.get_provider_for_model(model)

        if provider == 'anthropic':
            return await self._create_anthropic_message(model, max_tokens, system, messages, tools)
        elif provider == 'openai':
            return await self._create_openai_message(model, max_tokens, system, messages, tools)
        elif provider == 'google':
            return await self._create_google_message(model, max_tokens, system, messages, tools)
        else:
            raise ValueError(f"Unsupported provider for model: {model}")

    async def _create_anthropic_message(
        self,
        model: str,
        max_tokens: int,
        system: str,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[Any, TokenUsageInfo]:
        """Create message using Anthropic API."""
        # Build kwargs without tools parameter if not provided
        kwargs = {
            "model": model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": messages,
        }
        if tools:
            kwargs["tools"] = tools

        response = await self.anthropic_client.messages.create(**kwargs)

        # Extract token usage from Anthropic response
        token_usage = TokenUsageInfo(
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens
        )

        return response, token_usage

    async def _create_openai_message(
        self,
        model: str,
        max_tokens: int,
        system: str,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[Any, TokenUsageInfo]:
        """Create message using OpenAI API."""
        # Convert messages format from Anthropic to OpenAI
        openai_messages = [{"role": "system", "content": system}]

        for msg in messages:
            role = msg["role"]
            content = msg["content"]

            # Handle different content formats
            if isinstance(content, str):
                openai_messages.append({"role": role, "content": content})
            elif isinstance(content, list):
                # Extract text from content blocks
                text_content = ""
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        text_content += block.get("text", "")
                if text_content:
                    openai_messages.append({"role": role, "content": text_content})

        # Convert tools format if provided
        openai_tools = None
        if tools:
            openai_tools = [
                {
                    "type": "function",
                    "function": {
                        "name": tool["name"],
                        "description": tool["description"],
                        "parameters": tool["input_schema"]
                    }
                }
                for tool in tools
            ]

        response = await self.openai_client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            messages=openai_messages,
            tools=openai_tools if openai_tools else None
        )

        # Extract token usage from OpenAI response
        token_usage = TokenUsageInfo(
            input_tokens=response.usage.prompt_tokens,
            output_tokens=response.usage.completion_tokens
        )

        # Convert OpenAI response to Anthropic-like format
        converted_response = self._convert_openai_response(response)
        return converted_response, token_usage

    async def _create_google_message(
        self,
        model: str,
        max_tokens: int,
        system: str,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[Any, TokenUsageInfo]:
        """Create message using Google Generative AI."""
        self._configure_google()

        # Convert messages format
        gemini_model = genai.GenerativeModel(model)

        # Build prompt from system + messages
        prompt_parts = [system + "\n\n"]

        for msg in messages:
            role = msg["role"]
            content = msg["content"]

            if isinstance(content, str):
                prompt_parts.append(f"{role}: {content}\n")
            elif isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        prompt_parts.append(f"{role}: {block.get('text', '')}\n")

        prompt = "".join(prompt_parts)

        # Generate response
        response = await gemini_model.generate_content_async(
            prompt,
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=max_tokens
            )
        )

        # Extract token usage from Google response
        # Google API provides usage metadata
        input_tokens = getattr(response, 'usage_metadata', {}).get('prompt_token_count', 0) if hasattr(response, 'usage_metadata') else 0
        output_tokens = getattr(response, 'usage_metadata', {}).get('candidates_token_count', 0) if hasattr(response, 'usage_metadata') else 0

        token_usage = TokenUsageInfo(
            input_tokens=input_tokens,
            output_tokens=output_tokens
        )

        # Convert Google response to Anthropic-like format
        converted_response = self._convert_google_response(response)
        return converted_response, token_usage

    def _convert_openai_response(self, response) -> Any:
        """Convert OpenAI response to Anthropic-like format."""
        choice = response.choices[0]
        message = choice.message

        content = []

        if message.content:
            content.append({
                "type": "text",
                "text": message.content
            })

        if message.tool_calls:
            for tool_call in message.tool_calls:
                content.append({
                    "type": "tool_use",
                    "id": tool_call.id,
                    "name": tool_call.function.name,
                    "input": eval(tool_call.function.arguments) if tool_call.function.arguments else {}
                })

        # Create a mock response object with Anthropic-like structure
        class MockResponse:
            def __init__(self, content_blocks):
                self.content = [type('obj', (object,), block) for block in content_blocks]

        return MockResponse(content)

    def _convert_google_response(self, response) -> Any:
        """Convert Google response to Anthropic-like format."""
        content = []

        if response.text:
            content.append({
                "type": "text",
                "text": response.text
            })

        # Create a mock response object with Anthropic-like structure
        class MockResponse:
            def __init__(self, content_blocks):
                self.content = [type('obj', (object,), block) for block in content_blocks]

        return MockResponse(content)


# Global AI provider instance
ai_provider = AIProvider()
