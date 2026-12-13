import logging
import time
from dataclasses import dataclass
from typing import TypeVar

import httpx
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from app.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

_client = genai.Client(
    api_key=settings.llm_api_key,
    http_options=types.HttpOptions(timeout=settings.llm_timeout_seconds * 1000),
)


@dataclass
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: int


def _is_transient(exc: BaseException) -> bool:
    """Retry only errors that can succeed on a second try."""
    if isinstance(exc, errors.APIError):
        return exc.code == 429 or exc.code >= 500
    return isinstance(exc, (httpx.TimeoutException, httpx.TransportError))


@retry(
    retry=retry_if_exception(_is_transient),
    stop=stop_after_attempt(3),
    wait=wait_exponential(min=1, max=10),
    reraise=True,
)
def _call(contents: str, system: str | None, schema: type[BaseModel] | None = None) -> LLMResult:
    """One raw request to the model. Network retries happen here."""
    start = time.perf_counter()

    if schema is None:
        config = types.GenerateContentConfig(system_instruction=system)
    else:
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_schema=schema,
        )

    response = _client.models.generate_content(
        model=settings.llm_model, contents=contents, config=config
    )

    latency_ms = int((time.perf_counter() - start) * 1000)
    usage = response.usage_metadata
    result = LLMResult(
        text=response.text or "",
        input_tokens=usage.prompt_token_count or 0,
        output_tokens=usage.candidates_token_count or 0,
        latency_ms=latency_ms,
    )
    logger.info(
        "llm_call model=%s in=%d out=%d latency_ms=%d",
        settings.llm_model, result.input_tokens, result.output_tokens, result.latency_ms,
    )
    return result


def chat(prompt: str, system: str | None = None) -> LLMResult:
    """Plain text reply."""
    return _call(prompt, system)


def chat_structured(
    prompt: str, schema: type[T], system: str | None = None, max_repairs: int = 2
) -> tuple[T, LLMResult]:
    """Ask for JSON matching `schema`. If validation fails, send the error back and retry."""
    contents = prompt
    last_error: ValidationError | None = None

    for attempt in range(max_repairs + 1):
        result = _call(contents, system, schema)
        try:
            return schema.model_validate_json(result.text), result
        except ValidationError as exc:
            last_error = exc
            logger.warning("structured_output_invalid attempt=%d error=%s", attempt + 1, exc)
            contents = (
                f"{prompt}\n\nYour previous reply was invalid.\n"
                f"Reply:\n{result.text}\n\nValidation error:\n{exc}\n\n"
                "Return corrected JSON only."
            )

    raise last_error