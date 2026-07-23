"""
Single call site for the real LLM API. Every agent and every sub-agent
goes through this exact same function with a different system_prompt --
that's the proof there's no per-agent code branch. Swapping providers
(OpenAI / Anthropic) means editing this one file, not the 100 agent configs.
"""
import logging

from google import genai
from google.genai import types

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


def _is_quota_or_capacity_error(exc: Exception) -> bool:
    """True when another model tier might still have quota."""
    retryable_types = (
        "ResourceExhausted",
        "TooManyRequests",
        "ServiceUnavailable",
        "InternalServerError",
        "DeadlineExceeded",
        "ClientError",
    )
    if type(exc).__name__ in retryable_types:
        return True

    message = str(exc).lower()
    markers = (
        "429",
        "503",
        "resource_exhausted",
        "quota",
        "rate limit",
        "too many requests",
        "overloaded",
        "capacity",
        "unavailable",
    )
    return any(marker in message for marker in markers)


def _build_contents(messages: list[dict]) -> list[types.Content]:
    return [
        types.Content(
            role="user" if message["role"] == "user" else "model",
            parts=[types.Part.from_text(text=message["content"])],
        )
        for message in messages
    ]


def _generate_with_model(model_name: str, system_prompt: str, contents: list[types.Content]) -> str:
    response = _get_client().models.generate_content(
        model=model_name,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=1024,
        ),
    )
    return response.text.strip()


def generate_reply(system_prompt: str, messages: list[dict]) -> str:
    """
    messages: [{"role": "user"|"assistant", "content": "..."}, ...]
    Returns the assistant's reply text. Raises on API failure -- callers
    turn that into a 502 rather than a canned fallback string, so a
    broken key/outage never silently looks like a "working" agent.
    """
    contents = _build_contents(messages)
    model_chain = settings.gemini_model_chain
    last_error: Exception | None = None

    for index, model_name in enumerate(model_chain):
        try:
            reply = _generate_with_model(model_name, system_prompt, contents)
            if index > 0:
                logger.warning("Gemini fallback succeeded with model %s after earlier failures", model_name)
            return reply
        except Exception as exc:
            last_error = exc
            has_fallback = index < len(model_chain) - 1
            if has_fallback and _is_quota_or_capacity_error(exc):
                next_model = model_chain[index + 1]
                logger.warning(
                    "Gemini model %s unavailable (%s); trying fallback %s",
                    model_name,
                    exc,
                    next_model,
                )
                continue
            raise

    assert last_error is not None
    raise last_error
