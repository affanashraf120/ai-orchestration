import os
from typing import AsyncGenerator, Dict, List

import httpx
from dotenv import load_dotenv


class OpenRouterConfigError(RuntimeError):
    pass


OPENROUTER_ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"


def _get_api_key() -> str:
    """Get OpenRouter API key from environment.
    
    Priority order:
    1. OPENROUTER_API_KEY (preferred)
    2. API_KEY (fallback for backward compatibility)
    """
    load_dotenv(override=False)
    # Prioritize OPENROUTER_API_KEY, fallback to API_KEY for backward compatibility
    api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("API_KEY")
    if not api_key:
        raise OpenRouterConfigError(
            "OpenRouter API key not found. Set OPENROUTER_API_KEY (or API_KEY for backward compatibility) in your environment."
        )
    return api_key


def _default_headers() -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {_get_api_key()}",
        "Content-Type": "application/json",
        "HTTP-Referer": os.getenv("OPENROUTER_SITE_URL", "http://localhost"),
        "X-Title": os.getenv("OPENROUTER_APP_NAME", "AI Orchestration Backend"),
    }


async def complete_chat(
    messages: List[Dict[str, str]],
    model: str | None = None,
    temperature: float = 0.4,
) -> str:
    """Non-streaming chat completion. Returns full text."""
    payload = {
        "model": model or os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet"),
        "messages": messages,
        "temperature": temperature,
    }
    async with httpx.AsyncClient(timeout=httpx.Timeout(90.0)) as client:
        response = await client.post(
            OPENROUTER_ENDPOINT,
            headers=_default_headers(),
            json=payload,
        )
        response.raise_for_status()
    data = response.json()
    if not data.get("choices"):
        raise RuntimeError("OpenRouter response did not include choices.")
    content = data["choices"][0]["message"].get("content", "")
    return content or ""


async def complete_chat_stream(
    messages: List[Dict[str, str]],
    model: str | None = None,
    temperature: float = 0.4,
) -> AsyncGenerator[str, None]:
    """Streaming chat completion. Yields tokens as they arrive."""
    payload = {
        "model": model or os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet"),
        "messages": messages,
        "temperature": temperature,
        "stream": True,
    }
    async with httpx.AsyncClient(timeout=httpx.Timeout(90.0)) as client:
        async with client.stream(
            "POST",
            OPENROUTER_ENDPOINT,
            headers=_default_headers(),
            json=payload,
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.strip() or line.startswith(":"):
                    continue
                if line.startswith("data: "):
                    data_str = line[6:]  # Remove "data: " prefix
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        import json
                        data = json.loads(data_str)
                        choices = data.get("choices", [])
                        if choices:
                            delta = choices[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                    except json.JSONDecodeError:
                        continue

