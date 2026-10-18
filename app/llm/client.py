import logging
import time
from dataclasses import dataclass

from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings

logger = logging.getLogger(__name__)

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


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10), reraise=True)
def chat(prompt: str, system: str | None = None) -> LLMResult:
    """Send a prompt to the LLM and return the reply with usage stats."""
    start = time.perf_counter()

    response = _client.models.generate_content(
        model=settings.llm_model,
        contents=prompt,
        config=types.GenerateContentConfig(system_instruction=system),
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