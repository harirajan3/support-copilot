from datetime import date

import pytest

from app.agent import tools
from app.config import settings
from app.db.database import get_connection
from app.db.seed import seed

TODAY = date(2026, 12, 13)
LATE_SHIPPED, RECENT_DELIVERED, OLD_DELIVERED = 1042, 1043, 1044


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Every test gets its own fresh database, so tests never touch real data."""
    monkeypatch.setattr(settings, "db_path", str(tmp_path / "test.db"))
    seed(today=TODAY)


def email_for(order_id: int) -> str:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT c.email FROM orders o JOIN customers c ON c.id = o.customer_id WHERE o.id = ?",
            (order_id,),
        ).fetchone()
    return row["email"]


def refund_status(order_id: int) -> str:
    with get_connection() as conn:
        row = conn.execute("SELECT refund_status FROM orders WHERE id = ?", (order_id,)).fetchone()
    return row["refund_status"]


def test_order_status_needs_matching_email():
    assert tools.get_order_status(LATE_SHIPPED, "someone.else@example.com")["ok"] is False

    result = tools.get_order_status(LATE_SHIPPED, email_for(LATE_SHIPPED))
    assert result["ok"] is True
    assert result["status"] == "shipped"


def test_late_shipped_order_is_refund_eligible():
    result = tools.check_refund_eligibility(LATE_SHIPPED, email_for(LATE_SHIPPED), today=TODAY)
    assert result["eligible"] is True


def test_recent_delivery_is_refund_eligible():
    result = tools.check_refund_eligibility(RECENT_DELIVERED, email_for(RECENT_DELIVERED), today=TODAY)
    assert result["eligible"] is True


def test_old_delivery_is_not_refund_eligible():
    result = tools.check_refund_eligibility(OLD_DELIVERED, email_for(OLD_DELIVERED), today=TODAY)
    assert result["eligible"] is False
    assert "30-day" in result["reason"]


def test_initiate_refund_records_request_once():
    email = email_for(RECENT_DELIVERED)

    first = tools.initiate_refund(RECENT_DELIVERED, email, "changed my mind", today=TODAY)
    second = tools.initiate_refund(RECENT_DELIVERED, email, "changed my mind", today=TODAY)

    assert first["ok"] is True
    assert refund_status(RECENT_DELIVERED) == "requested"
    assert second["ok"] is False


def test_initiate_refund_refuses_ineligible_order():
    result = tools.initiate_refund(OLD_DELIVERED, email_for(OLD_DELIVERED), "too late", today=TODAY)

    assert result["ok"] is False
    assert refund_status(OLD_DELIVERED) == "none"


def test_create_ticket_validates_input():
    assert tools.create_ticket("   ")["ok"] is False
    assert tools.create_ticket("Wrong item", order_id=1042, priority="urgent")["ok"] is False

    ok = tools.create_ticket("Wrong item received", customer_email="a@example.com", order_id=1042)
    assert ok["ok"] is True
    assert ok["ticket_id"] >= 1