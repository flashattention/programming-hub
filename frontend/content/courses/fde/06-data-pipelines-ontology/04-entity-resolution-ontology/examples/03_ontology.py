"""예제 3: 객체·링크로 작은 온톨로지를 만들고 질의하기"""

import networkx as nx

G = nx.Graph()

G.add_node("C:1", type="Customer", name="대성상사", region="부산")
G.add_node("C:4", type="Customer", name="바다수산", region="부산")
G.add_node("O:HB-8001", type="Order", status="PAID", amount_cents=42000)
G.add_node("O:HB-8002", type="Order", status="SHIPPED", amount_cents=17000)
G.add_node("S:7001", type="Shipment", status="DELIVERED")

G.add_edge("C:1", "O:HB-8001", rel="places")
G.add_edge("C:4", "O:HB-8002", rel="places")
G.add_edge("S:7001", "O:HB-8001", rel="delivers")

print("=== 대성상사의 주문 ===")
for neighbor in G.neighbors("C:1"):
    if G.nodes[neighbor]["type"] == "Order":
        print(neighbor, G.nodes[neighbor])

print("\n=== HB-8001 과 연결된 것 ===")
for neighbor in G.neighbors("O:HB-8001"):
    print(neighbor, G.nodes[neighbor]["type"], G.edges["O:HB-8001", neighbor]["rel"])
