"""예제 2: 컬렉션 — list, dict, set, tuple 을 언제 쓰는가

4/13 배송 결과를 네 가지 그릇에 담아 보며 각각이 잘하는 일을 확인합니다.
"""
from collections import Counter

# 주문 하나 = dict, 주문 목록 = dict 의 list
orders = [
    {"order_id": "HB-3001", "shipper": "대성상사", "region": "인천", "driver": "D09", "amount": 290000, "status": "DELIVERED"},
    {"order_id": "HB-3002", "shipper": "바다수산", "region": "부산", "driver": "D11", "amount": 84000, "status": "FAILED"},
    {"order_id": "HB-3003", "shipper": "한결가구", "region": "경기", "driver": "D07", "amount": 1250000, "status": "DELIVERED"},
    {"order_id": "HB-3004", "shipper": "바다수산", "region": "부산", "driver": "D11", "amount": 45000, "status": "DELIVERED"},
    {"order_id": "HB-3005", "shipper": "오름전자", "region": "서울", "driver": "D03", "amount": 640000, "status": "FAILED"},
    {"order_id": "HB-3006", "shipper": "대성상사", "region": "서울", "driver": "D03", "amount": 174000, "status": "DELIVERED"},
    {"order_id": "HB-3007", "shipper": "바다수산", "region": "부산", "driver": "D11", "amount": 96000, "status": "FAILED"},
]

# ---- 1) list: 순서가 있는 모음. 인덱스, 길이, 추가
print("=== 1) list ===")
ids = []
for o in orders:
    ids.append(o["order_id"])
print("주문 ID:", ids)
print("첫 번째:", ids[0], "/ 마지막:", ids[-1], "/ 앞의 3개:", ids[:3], "/ 개수:", len(ids))
print("'HB-3005' in ids ?", "HB-3005" in ids)

# ---- 2) dict: 이름(키)으로 찾기. 키가 없을 때의 세 가지 방법
print("\n=== 2) dict ===")
by_id = {}
for o in orders:
    by_id[o["order_id"]] = o               # 주문 ID → 주문. 이제 찾기가 한 번에 된다
print("HB-3003 의 화주:", by_id["HB-3003"]["shipper"])
print("없는 키 .get :", by_id.get("HB-9999"))
print("기본값 .get   :", by_id.get("HB-9999", "주문 없음"))
try:
    by_id["HB-9999"]
except KeyError as e:
    print("[] 로 꺼내면 KeyError:", e)

# ---- 3) dict 로 세기와 더하기 (셸의 sort | uniq -c, awk 배열 합계)
print("\n=== 3) 그룹별 세기·합계 ===")
fail_count = {}
amount_by_shipper = {}
for o in orders:
    if o["status"] == "FAILED":
        fail_count[o["driver"]] = fail_count.get(o["driver"], 0) + 1
    amount_by_shipper[o["shipper"]] = amount_by_shipper.get(o["shipper"], 0) + o["amount"]
print("기사별 실패:", fail_count)
print("화주별 금액:", amount_by_shipper)
print("Counter 로 :", Counter(o["driver"] for o in orders if o["status"] == "FAILED").most_common())

# ---- 4) dict 순회: keys / values / items
print("\n=== 4) items() 로 키와 값을 함께 ===")
for shipper, amount in amount_by_shipper.items():
    print(f"  {shipper}: {amount:,}원")

# ---- 5) set: 중복 없는 모음, 집합 연산
print("\n=== 5) set ===")
regions = {o["region"] for o in orders}
print("오늘 배송 지역:", sorted(regions))
yesterday = {"서울", "부산", "대구", "경기"}
print("오늘만 있는 지역 (차집합)   :", sorted(regions - yesterday))
print("이틀 다 있는 지역 (교집합)  :", sorted(regions & yesterday))
print("둘 중 하나라도 (합집합)     :", sorted(regions | yesterday))
dup_rows = ["HB-3001", "HB-3002", "HB-3001", "HB-3003", "HB-3002"]
print("중복 제거 set (순서 사라짐) :", set(dup_rows))
print("순서 유지 중복 제거         :", list(dict.fromkeys(dup_rows)))

# ---- 6) tuple: 바뀌지 않는 묶음. 언패킹, dict 의 키
print("\n=== 6) tuple ===")
point = ("WH-ICN", "인천")
code, city = point
print(f"{code=} {city=}")
pair_count = Counter((o["region"], o["status"]) for o in orders)   # (지역, 상태) 튜플을 키로
print("(부산, FAILED) 건수:", pair_count[("부산", "FAILED")])

# ---- 7) 별칭(alias)의 함정: = 은 복사가 아니다
print("\n=== 7) 복사의 함정 ===")
original = orders[0]
alias = original
alias["status"] = "RETURNED"
print("alias 를 바꿨는데 original 도:", original["status"])
original["status"] = "DELIVERED"
copied = dict(original)          # 새 dict 만들기 (얕은 복사)
copied["status"] = "RETURNED"
print("복사본을 바꾼 뒤 original  :", original["status"])
