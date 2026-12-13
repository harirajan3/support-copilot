import pytest
from pydantic import ValidationError

import app.llm.client as client
from app.llm.client import LLMResult
from app.schemas import LLMAnswer

GOOD = '{"answer":"ok","used_context":[1],"intent":"refund","needs_human":false}'


def test_invalid_json_is_repaired_with_the_error_fed_back(monkeypatch):
    replies = iter(["not json at all", GOOD])
    prompts = []

    def fake_call(contents, system, schema=None):
        prompts.append(contents)
        return LLMResult(next(replies), 1, 1, 1)

    monkeypatch.setattr(client, "_call", fake_call)

    parsed, _ = client.chat_structured("question", LLMAnswer)

    assert parsed.answer == "ok"
    assert len(prompts) == 2
    assert "invalid" in prompts[1]


def test_gives_up_after_max_repairs(monkeypatch):
    calls = []

    def always_bad(contents, system, schema=None):
        calls.append(1)
        return LLMResult("nope", 1, 1, 1)

    monkeypatch.setattr(client, "_call", always_bad)

    with pytest.raises(ValidationError):
        client.chat_structured("question", LLMAnswer, max_repairs=2)

    assert len(calls) == 3