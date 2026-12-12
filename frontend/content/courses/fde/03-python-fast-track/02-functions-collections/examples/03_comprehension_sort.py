"""예제 3: 컴프리헨션과 정렬 — 고르고, 바꾸고, 줄 세우기

for + if + append 세 줄을 한 줄로 줄이는 컴프리헨션과,
sorted(key=...) 로 '금액 큰 순, 같으면 주문번호 순' 같은 업무 정렬을 해 봅니다.
"""
from collections import defaultdict

orders = [
    {"order_id": "HB-3001", "shipper": "대성상사", "region": "인천", "driver": "D09", "amount": 290000, "status": "DELIVERED"},
    {"order_id": "HB-3002", "shipper": "바다수산", "region": "부산", "driver": "D11", "amount": 84000, "status": "FAILED"},
    {"order_id": "HB-3003", "shipper": "한결가구", "region": "경기", "driver": "D07", "amount": 1250000, "status": "DELIVERED"},
    {"order_id": "HB-3004", "shipper": "바다수산", "region": "부산", "driver": "D11", "amount": 45000, "status": "DELIVERED"},
    {"order_id": "HB-3005", "shipper": "오름전자", "region": "서울", "driver": "D03", "amount": 640000, "status": "FAILED"},
    {"order_id": "HB-3006", "shipper": "대성상사", "region": "서울", "driver": "D03", "amount": 174000, "status": "DELIVERED"},
    {"order_id": "HB-3007", "shipper": "바다수산", "region": "부산", "driver": "D11", "amount": 96000, "status": "FAILED"},
    {"order_id": "HB-3008", "shipper": "오름전자", "region": "대구", "driver": "D14", "amount": 290000, "status": "OUT_FOR_DELIVERY"},
]

# ---- 1) 리스트 컴프리헨션 = for + if + append
print("=== 1) 리스트 컴프리헨션 ===")
failed_ids = []
for o in orders:
    if o["status"] == "FAILED":
        failed_ids.append(o["order_id"])
print("for 문      :", failed_ids)
print("컴프리헨션  :", [o["order_id"] for o in orders if o["status"] == "FAILED"])
print("값 바꾸기    :", [f"{o['amount'] // 1000}천원" for o in orders[:3]])

# ---- 2) dict / set 컴프리헨션
print("\n=== 2) dict·set 컴프리헨션 ===")
amount_of = {o["order_id"]: o["amount"] for o in orders}
print("주문→금액:", amount_of)
print("화주 집합:", {o["shipper"] for o in orders})

# ---- 3) 합계·최대·존재 여부 — 제너레이터 식을 함수에 바로
print("\n=== 3) sum / max / any / all ===")
print("총 금액     :", f"{sum(o['amount'] for o in orders):,}")
print("가장 큰 주문:", max(orders, key=lambda o: o["amount"])["order_id"])
print("실패 있음?  :", any(o["status"] == "FAILED" for o in orders))
print("전부 HB- ?  :", all(o["order_id"].startswith("HB-") for o in orders))

# ---- 4) 정렬: sorted 는 새 리스트, .sort() 는 제자리
print("\n=== 4) 정렬 ===")
print("금액 오름차순:", [o["order_id"] for o in sorted(orders, key=lambda o: o["amount"])])
print("금액 내림차순:", [o["order_id"] for o in sorted(orders, key=lambda o: o["amount"], reverse=True)])
# 금액 큰 순, 같으면 주문번호 오름차순 → 숫자에 - 를 붙여 방향을 뒤집는다
ranked = sorted(orders, key=lambda o: (-o["amount"], o["order_id"]))
print("금액↓ 주문번호↑:", [(o["order_id"], o["amount"]) for o in ranked[:4]])

# ---- 5) 문자열 숫자 정렬의 함정
print("\n=== 5) 문자열로 된 숫자 정렬 ===")
ids = ["HB-9998", "HB-3001", "HB-10002"]   # 주문번호가 다섯 자리로 넘어간 날
print("그냥 정렬       :", sorted(ids), "← 글자 순서라 'HB-1…' 이 맨 앞")
print("숫자 부분으로   :", sorted(ids, key=lambda s: int(s.split("-")[1])))

# ---- 6) 그룹으로 묶기: defaultdict(list)
print("\n=== 6) 지역별로 묶기 ===")
by_region = defaultdict(list)
for o in orders:
    by_region[o["region"]].append(o["order_id"])
for region, ids_in_region in sorted(by_region.items()):
    print(f"  {region}: {ids_in_region}")

# ---- 7) 보고서: 화주별 합계를 큰 순으로 (셸의 awk 배열 + sort -k2 -nr)
print("\n=== 7) 화주별 금액 순위 ===")
total = defaultdict(int)
for o in orders:
    total[o["shipper"]] += o["amount"]
for rank, (shipper, amount) in enumerate(sorted(total.items(), key=lambda kv: kv[1], reverse=True), start=1):
    print(f"  {rank}. {shipper:<5} {amount:>12,}원")
