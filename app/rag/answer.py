from app.llm.client import chat_structured
from app.rag.retriever import search
from app.schemas import Intent, LLMAnswer

# Chunks farther than this are treated as unrelated. A starting guess; we tune it in Step 9.
MAX_DISTANCE = 0.6

FALLBACK = (
    "I don't have enough information to answer that. "
    "I'll connect you with a human support agent."
)

SYSTEM_PROMPT = """You are ShopEasy's customer support assistant.

Rules:
- Answer ONLY from the numbered context provided. Never use outside knowledge.
- Never invent policies, prices, numbers, or dates.
- If the context does not contain the answer, set needs_human to true, leave used_context empty,
  and say you will connect the customer with a human agent.
- If rules differ by situation (for example domestic vs international, or by tier),
  state each condition clearly instead of picking one.
- Cite passages inline with [1], [2] after the relevant sentence.
- In used_context, list only the passage numbers your answer actually relies on.
- Be brief and friendly."""


def answer_question(question: str, k: int = 5) -> dict:
    hits = [h for h in search(question, k=k) if h["distance"] <= MAX_DISTANCE]

    if not hits:
        return {
            "answer": FALLBACK,
            "intent": Intent.other,
            "sources": [],
            "needs_human": True,
        }

    context = "\n\n".join(
        f"[{i}] ({h['source']} > {h['section']})\n{h['text']}"
        for i, h in enumerate(hits, start=1)
    )
    prompt = f"Context:\n{context}\n\nQuestion: {question}"

    parsed, _ = chat_structured(prompt, LLMAnswer, system=SYSTEM_PROMPT)

    # Keep only valid passage numbers, so the model cannot cite something that doesn't exist.
    used = sorted({n for n in parsed.used_context if 1 <= n <= len(hits)})

    # Groundedness guard: a confident answer that cites nothing is treated as unsupported.
    needs_human = parsed.needs_human or not used

    return {
        "answer": parsed.answer,
        "intent": parsed.intent,
        "sources": [
            {
                "source": hits[n - 1]["source"],
                "section": hits[n - 1]["section"],
                "distance": hits[n - 1]["distance"],
            }
            for n in used
        ],
        "needs_human": needs_human,
    }