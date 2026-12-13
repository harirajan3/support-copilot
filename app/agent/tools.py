from datetime import date, datetime, timedelta

from app.db.database import get_connection
from app.rag.answer import MAX_DISTANCE
from app.rag.retriever import search

REFUND_WINDOW_DAYS = 30
LATE_ORDER_GRACE_DAYS = 7
VALID_PRIORITIES = {"low", "normal", "high"}

# One message for "wrong ID" and "wrong email", so nobody can probe which orders exist.
_NOT_FOUND = {"ok": False, "error": "No order found for that order ID and email."}


def _load_order(conn, order_id: int, email: str):
    return conn.execute(
        """SELECT o.* FROM orders o
           JOIN customers c ON c.id = o.customer_id
           WHERE o.id = ? AND lower(c.email) = lower(?)""",
        (order_id, email.strip()),
    ).fetchone()


def _eligibility(order, today: date) -> tuple[bool, str]:
    """Business rules from refund_policy.md. Decided in code, never by the LLM."""
    if order["refund_status"] != "none":
        return False, "A refund has already been requested for this order."
    if order["status"] == "cancelled":
        return False, "This order was cancelled, so there is nothing to refund."
    if order["status"] == "processing":
        return False, "This order has not shipped yet. It can be cancelled instead."

    if order["status"] == "delivered":
        days = (today - date.fromisoformat(order["delivered_date"])).days
        if days <= REFUND_WINDOW_DAYS:
            return True, f"Delivered {days} days ago, within the {REFUND_WINDOW_DAYS}-day refund window."
        return False, (
            f"Delivered {days} days ago, outside the {REFUND_WINDOW_DAYS}-day refund window. "
            "If the item is defective, a warranty claim may still be possible."
        )

    # shipped or out_for_delivery
    late_by = (today - date.fromisoformat(order["estimated_delivery"])).days
    if late_by > LATE_ORDER_GRACE_DAYS:
        return True, (
            f"The order is {late_by} days past its estimated delivery date "
            f"(more than {LATE_ORDER_GRACE_DAYS}), so it qualifies for a refund or replacement."
        )
    return False, (
        "The order is not late enough for a refund yet. Late-order refunds open more than "
        f"{LATE_ORDER_GRACE_DAYS} days after the estimated delivery date."
    )


def search_knowledge_base(query: str, k: int = 4) -> list[dict]:
    """Search ShopEasy policy documents for general questions about rules and procedures."""
    return [h for h in search(query, k=k) if h["distance"] <= MAX_DISTANCE]


def get_order_status(order_id: int, email: str) -> dict:
    """Look up one order. Needs the order ID and the email on the account."""
    with get_connection() as conn:
        order = _load_order(conn, order_id, email)
    if order is None:
        return _NOT_FOUND
    return {
        "ok": True,
        "order_id": order["id"],
        "item": order["item_name"],
        "amount_rupees": order["amount"],
        "status": order["status"],
        "shipping_method": order["shipping_method"],
        "order_date": order["order_date"],
        "estimated_delivery": order["estimated_delivery"],
        "delivered_date": order["delivered_date"],
        "refund_status": order["refund_status"],
    }


def check_refund_eligibility(order_id: int, email: str, today: date | None = None) -> dict:
    """Read-only: say whether an order qualifies for a refund under the policy, and why."""
    today = today or date.today()
    with get_connection() as conn:
        order = _load_order(conn, order_id, email)
    if order is None:
        return _NOT_FOUND
    eligible, reason = _eligibility(order, today)
    return {
        "ok": True,
        "order_id": order["id"],
        "eligible": eligible,
        "reason": reason,
        "amount_rupees": order["amount"],
    }


def initiate_refund(order_id: int, email: str, reason: str, today: date | None = None) -> dict:
    """Record a refund request. Changes data. Re-checks eligibility itself."""
    today = today or date.today()
    with get_connection() as conn:
        order = _load_order(conn, order_id, email)
        if order is None:
            return _NOT_FOUND
        eligible, why = _eligibility(order, today)
        if not eligible:
            return {"ok": False, "error": why}
        conn.execute("UPDATE orders SET refund_status = 'requested' WHERE id = ?", (order_id,))
    return {
        "ok": True,
        "order_id": order_id,
        "amount_rupees": order["amount"],
        "message": "Refund request recorded. Our team will review it and update you by email.",
    }


def create_ticket(
    summary: str,
    customer_email: str | None = None,
    order_id: int | None = None,
    priority: str = "normal",
) -> dict:
    """Open a support ticket for a human agent to handle."""
    if not summary.strip():
        return {"ok": False, "error": "A ticket needs a summary."}
    if priority not in VALID_PRIORITIES:
        return {"ok": False, "error": f"Priority must be one of {sorted(VALID_PRIORITIES)}."}

    with get_connection() as conn:
        cursor = conn.execute(
            """INSERT INTO tickets (customer_email, order_id, summary, priority, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (customer_email, order_id, summary.strip(), priority,
             datetime.now().isoformat(timespec="seconds")),
        )
    return {"ok": True, "ticket_id": cursor.lastrowid}