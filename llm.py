from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI

from app.core.config import Settings
from app.core.errors import LLMUnavailable
from app.core.logging import get_logger

log = get_logger("llm")


class LLMProvider:
    """The single place that talks to the LLM. One client, one timeout."""

    def __init__(self, settings: Settings):
        self._model = settings.openai_model
        self._client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            timeout=settings.llm_timeout_seconds,
        )

    async def chat(self, messages: list[dict], tools: list[dict] | None = None):
        kwargs = {"model": self._model, "messages": messages}
        if tools:
            kwargs["tools"] = tools
        try:
            resp = await self._client.chat.completions.create(**kwargs)
        except (APITimeoutError, APIConnectionError, APIStatusError) as exc:
            log.error("llm_call_failed", error=type(exc).__name__)
            raise LLMUnavailable("The AI service is unavailable, try again later.") from exc
        return resp.choices[0].message
