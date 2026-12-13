from pprint import pprint

from app.agent import tools

EMAIL_1042 = "karthik.raman@example.com"

print("Order 1042, correct email:")
pprint(tools.get_order_status(1042, EMAIL_1042))

print("\nOrder 1042, wrong email:")
pprint(tools.get_order_status(1042, "someone.else@example.com"))

print("\nRefund eligibility for 1042:")
pprint(tools.check_refund_eligibility(1042, EMAIL_1042))

print("\nKnowledge base search:")
for hit in tools.search_knowledge_base("how long does a refund take"):
    print(f"  {hit['distance']:.3f}  {hit['source']} > {hit['section']}")