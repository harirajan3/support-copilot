import random
from datetime import date, timedelta

from app.db.database import get_connection, init_db

CUSTOMERS = [
    ("Aarav Sharma", "aarav.sharma@example.com"),
    ("Priya Nair", "priya.nair@example.com"),
    ("Karthik Raman", "karthik.raman@example.com"),
    ("Sneha Iyer", "sneha.iyer@example.com"),
    ("Rohan Mehta", "rohan.mehta@example.com"),
    ("Divya Krishnan", "divya.krishnan@example.com"),
    ("Arjun Reddy", "arjun.reddy@example.com"),
    ("Meera Patel", "meera.patel@example.com"),
    ("Vikram Singh", "vikram.singh@example.com"),
    ("Ananya Das", "ananya.das@example.com"),
    ("Suresh Kumar", "suresh.kumar@example.com"),
    ("Lakshmi Menon", "lakshmi.menon@example.com"),
]

ITEMS = [
    ("Wireless Earbuds", 1999), ("Phone Case", 399), ("Smartwatch", 4999),
    ("Bluetooth Speaker", 2499), ("USB-C Cable", 299), ("Power Bank", 1499),
    ("Laptop Sleeve", 899), ("Desk Lamp", 1199), ("Running Shoes", 2999),
    ("Backpack", 1799),
]

STATUSES = ["processing", "shipped", "out_for_delivery", "delivered", "cancelled"]
WEIGHTS = [6, 10, 6, 22, 6]


def _iso(d: date | None) -> str | None:
    return d.isoformat() if d else None


def _random_order(rng: random.Random, today: date, order_id: int) -> dict:
    status = rng.choices(STATUSES, weights=WEIGHTS)[0]
    method = rng.choice(["standard", "express"])
    delivered = None

    if status == "processing":
        ordered = today - timedelta(days=rng.randint(0, 1))
    elif status == "shipped":
        ordered = today - timedelta(days=rng.randint(2, 5))
    elif status == "out_for_delivery":
        ordered = today - timedelta(days=rng.randint(4, 7))
    elif status == "delivered":
        delivered = today - timedelta(days=rng.randint(1, 45))
        ordered = delivered - timedelta(days=rng.randint(3, 8))
    else:  # cancelled
        ordered = today - timedelta(days=rng.randint(1, 20))

    item, amount = rng.choice(ITEMS)
    transit = 6 if method == "standard" else 3
    return {
        "id": order_id,
        "customer_id": rng.randint(1, len(CUSTOMERS)),
        "item_name": item,
        "amount": amount,
        "status": status,
        "shipping_method": method,
        "order_date": _iso(ordered),
        "estimated_delivery": _iso(ordered + timedelta(days=transit)),
        "delivered_date": _iso(delivered),
        "refund_status": "none",
    }


def _demo_orders(today: date) -> list[dict]:
    """Fixed orders for demos and tests, so behaviour is predictable."""

    def ago(n: int) -> str:
        return _iso(today - timedelta(days=n))

    return [
        # Shipped 20 days ago, estimate was 13 days ago: late enough for a refund
        dict(id=1042, customer_id=3, item_name="Smartwatch", amount=4999,
             status="shipped", shipping_method="standard", order_date=ago(20),
             estimated_delivery=ago(13), delivered_date=None, refund_status="none"),
        # Delivered 10 days ago: inside the 30-day refund window
        dict(id=1043, customer_id=5, item_name="Bluetooth Speaker", amount=2499,
             status="delivered", shipping_method="express", order_date=ago(14),
             estimated_delivery=ago(11), delivered_date=ago(10), refund_status="none"),
        # Delivered 40 days ago: outside the refund window
        dict(id=1044, customer_id=7, item_name="Running Shoes", amount=2999,
             status="delivered", shipping_method="standard", order_date=ago(46),
             estimated_delivery=ago(40), delivered_date=ago(40), refund_status="none"),
    ]


def seed(today: date | None = None) -> int:
    """Rebuild the demo data from scratch. Returns the number of orders."""
    today = today or date.today()
    rng = random.Random(42)  # fixed seed: same data every run
    init_db()

    orders = {o["id"]: o for o in (_random_order(rng, today, 1001 + n) for n in range(50))}
    orders.update({o["id"]: o for o in _demo_orders(today)})

    with get_connection() as conn:
        conn.execute("DELETE FROM tickets")
        conn.execute("DELETE FROM orders")
        conn.execute("DELETE FROM customers")
        conn.executemany(
            "INSERT INTO customers (id, name, email) VALUES (?, ?, ?)",
            [(i, name, email) for i, (name, email) in enumerate(CUSTOMERS, start=1)],
        )
        conn.executemany(
            """INSERT INTO orders (id, customer_id, item_name, amount, status,
                   shipping_method, order_date, estimated_delivery, delivered_date,
                   refund_status)
               VALUES (:id, :customer_id, :item_name, :amount, :status,
                   :shipping_method, :order_date, :estimated_delivery,
                   :delivered_date, :refund_status)""",
            list(orders.values()),
        )
    return len(orders)