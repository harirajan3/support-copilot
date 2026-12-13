from enum import Enum

from pydantic import BaseModel, Field


class Intent(str, Enum):
    refund = "refund"
    returns = "return"
    shipping = "shipping"
    order_status = "order_status"
    cancellation = "cancellation"
    payment = "payment"
    account = "account"
    warranty = "warranty"
    loyalty = "loyalty"
    promotions = "promotions"
    privacy = "privacy"
    contact = "contact"
    other = "other"


class LLMAnswer(BaseModel):
    """What the model must return. Validated on every call."""

    answer: str = Field(description="Reply to the customer, with inline citations like [1].")
    used_context: list[int] = Field(
        description="Numbers of the context passages the answer actually relies on."
    )
    intent: Intent = Field(description="The topic of the customer's question.")
    needs_human: bool = Field(
        description="True if the context does not contain enough information to answer."
    )


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class Source(BaseModel):
    source: str
    section: str
    distance: float


class ChatResponse(BaseModel):
    answer: str
    intent: Intent
    sources: list[Source]
    needs_human: bool