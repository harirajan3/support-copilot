from fastapi.testclient import TestClient

import app.rag.answer as answer
from app.llm.client import LLMResult
from app.main import app
from app.schemas import Intent, LLMAnswer

client = TestClient(app)

HIT = {
    "text": "Refund Policy - Refund window\nWithin 30 days.",
    "source": "refund_policy.md",
    "section": "Refund window",
    "distance": 0.2,
}
OTHER_HIT = {**HIT, "source": "return_process.md", "section": "Packing"}
RESULT = LLMResult("{}", 10, 5, 100)


def fake_llm(parsed: LLMAnswer):
    return lambda prompt, schema, system=None: (parsed, RESULT)


def test_only_cited_sources_are_returned(monkeypatch):
    monkeypatch.setattr(answer, "search", lambda q, k=5: [HIT, OTHER_HIT])
    monkeypatch.setattr(
        answer,
        "chat_structured",
        fake_llm(
            LLMAnswer(
                answer="You have 30 days. [1]",
                used_context=[1],
                intent=Intent.refund,
                needs_human=False,
            )
        ),
    )

    body = client.post("/chat", json={"message": "How long to return?"}).json()

    assert body["intent"] == "refund"
    assert [s["source"] for s in body["sources"]] == ["refund_policy.md"]
    assert body["needs_human"] is False


def test_invalid_citation_numbers_are_dropped(monkeypatch):
    monkeypatch.setattr(answer, "search", lambda q, k=5: [HIT])
    monkeypatch.setattr(
        answer,
        "chat_structured",
        fake_llm(
            LLMAnswer(
                answer="30 days. [1] [9]",
                used_context=[1, 9],
                intent=Intent.refund,
                needs_human=False,
            )
        ),
    )

    body = client.post("/chat", json={"message": "How long to return?"}).json()

    assert len(body["sources"]) == 1


def test_answer_without_citations_is_flagged_for_human(monkeypatch):
    monkeypatch.setattr(answer, "search", lambda q, k=5: [HIT])
    monkeypatch.setattr(
        answer,
        "chat_structured",
        fake_llm(
            LLMAnswer(
                answer="Probably 60 days.",
                used_context=[],
                intent=Intent.refund,
                needs_human=False,
            )
        ),
    )

    body = client.post("/chat", json={"message": "How long to return?"}).json()

    assert body["needs_human"] is True


def test_irrelevant_question_skips_llm_and_escalates(monkeypatch):
    monkeypatch.setattr(
        answer,
        "search",
        lambda q, k=5: [{"text": "x", "source": "a.md", "section": "s", "distance": 0.9}],
    )

    def must_not_be_called(*args, **kwargs):
        raise AssertionError("LLM should not be called")

    monkeypatch.setattr(answer, "chat_structured", must_not_be_called)

    body = client.post("/chat", json={"message": "weather in Paris?"}).json()

    assert body["needs_human"] is True
    assert body["sources"] == []
    assert body["intent"] == "other"


def test_empty_message_is_rejected():
    assert client.post("/chat", json={"message": ""}).status_code == 422