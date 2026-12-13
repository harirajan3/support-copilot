from app.db.database import get_connection
from app.db.seed import seed

if __name__ == "__main__":
    count = seed()
    print(f"Seeded {count} orders.\n")
    print("Demo orders (use these to try the tools):")
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT o.id, o.item_name, o.status, c.email
               FROM orders o JOIN customers c ON c.id = o.customer_id
               WHERE o.id IN (1042, 1043, 1044) ORDER BY o.id"""
        ).fetchall()
    for r in rows:
        print(f"  order {r['id']}: {r['item_name']:<18} {r['status']:<10} {r['email']}")