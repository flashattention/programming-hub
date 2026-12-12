# 집계와 그룹핑: 딕셔너리의 리스트 다루기

orders = [
    {"id": "A1", "customer": "kim", "category": "전자", "amount": 59000, "coupon": "WELCOME"},
    {"id": "A2", "customer": "lee", "category": "문구", "amount": 4500},
    {"id": "A3", "customer": "kim", "category": "문구", "amount": 12000},
    {"id": "A4", "customer": "park", "category": "전자", "amount": 289000, "coupon": None},
    {"id": "A5", "customer": "lee", "category": "전자", "amount": 25000},
]

print("== 1) 키별 누적: get(k, 0) + x ==")
spend = {}
for order in orders:
    customer = order["customer"]
    spend[customer] = spend.get(customer, 0) + order["amount"]
    print(f"  {order['id']} 처리 후: {spend}")

print()
print("== 2) 키별 개수 ==")
count_by_category = {}
for order in orders:
    category = order["category"]
    count_by_category[category] = count_by_category.get(category, 0) + 1
print(count_by_category)

print()
print("== 3) 키별 묶기: setdefault(k, []).append(x) ==")
ids_by_category = {}
for order in orders:
    ids_by_category.setdefault(order["category"], []).append(order["id"])
print(ids_by_category)

print()
print("== 4) get 으로 묶으면: 저장되지 않습니다 (버그) ==")
broken = {}
for order in orders:
    broken.get(order["category"], []).append(order["id"])  # 임시 리스트에 append 하고 버림
print("결과:", broken)

print()
print("== 5) 같은 일을 if 로 풀어 쓰면 ==")
verbose = {}
for order in orders:
    category = order["category"]
    if category not in verbose:
        verbose[category] = []
    verbose[category].append(order["id"])
print(verbose == ids_by_category)

print()
print("== 6) '키가 없음' 과 '값이 None' 은 다릅니다 ==")
for order in orders:
    has_key = "coupon" in order
    used = bool(order.get("coupon"))
    print(f"  {order['id']}: 키 있음={has_key!s:<5} 실제 사용={used}")

print()
print("== 7) 집계 결과에서 최댓값 찾기 ==")
top_customer = None
for customer, total in spend.items():
    if top_customer is None or total > spend[top_customer]:
        top_customer = customer
print("최다 구매 고객:", top_customer, f"({spend[top_customer]:,}원)")

print()
print("== 8) 조회용 색인 만들기: id → 주문 ==")
order_by_id = {}
for order in orders:
    order_by_id[order["id"]] = order
print("A4 의 고객:", order_by_id["A4"]["customer"])  # 리스트를 다시 뒤지지 않고 바로 찾습니다
