# min / max / any / all 과 bisect
import bisect
from operator import itemgetter

orders = [
    ("A1", "kim", 59000),
    ("A2", "lee", 4500),
    ("A3", "park", 289000),
    ("A4", "choi", 59000),
]

print("== min / max 와 key: '항목 전체'가 나옵니다 ==")
print("최소 금액 주문:", min(orders, key=itemgetter(2)))
print("최대 금액 주문:", max(orders, key=itemgetter(2)))
print("가장 긴 이름:", max(["kim", "park", "choi"], key=len), "← 동률이면 처음 만난 것")
print("금액 합계:", sum(amount for _, _, amount in orders))

print()
print("== 빈 묶음: default 가 없으면 ValueError ==")
big_orders = [order for order in orders if order[2] >= 1_000_000]
print("default 사용:", max(big_orders, key=itemgetter(2), default=None))
try:
    max(big_orders, key=itemgetter(2))
except ValueError as error:
    print("ValueError:", error)

print()
print("== any / all: 결과가 정해지면 멈춥니다 ==")
print("10만 원 이상이 하나라도 있는가:", any(amount >= 100000 for _, _, amount in orders))
print("모두 0 보다 큰가:", all(amount > 0 for _, _, amount in orders))
checked = []
any(checked.append(order_id) or amount < 10000 for order_id, _, amount in orders)
print("any 가 실제로 확인한 주문:", checked, "← A2 에서 참이 나와 멈췄습니다")

print()
print("== 빈 묶음의 함정 ==")
print("all([]) =", all([]), "/ any([]) =", any([]))
no_orders = []
if no_orders and all(amount > 0 for _, _, amount in no_orders):
    print("출고 진행")
else:
    print("주문이 없으면 '모두 정상'으로 넘어가지 않게 비어 있는지 먼저 확인")

print()
print("== bisect: 정렬된 리스트에서 들어갈 위치 찾기 ==")
limits = [2, 5, 10, 20]
for weight in [0.5, 2, 2.1, 7.5, 20, 31]:
    left = bisect.bisect_left(limits, weight)
    right = bisect.bisect_right(limits, weight)
    print(f"  {weight:>4} → bisect_left {left}, bisect_right {right}")
print("  경계값(2, 20)에서만 left 와 right 가 다릅니다")

print()
print("== 구간 매핑 1: 무게 → 배송비 (상한 '이하' → bisect_left) ==")
fees = [3000, 4000, 6000, 9000, 15000]  # 구간 5개: ~2, ~5, ~10, ~20, 20 초과
for weight in [0.5, 2, 2.1, 7.5, 20, 31]:
    fee = fees[bisect.bisect_left(limits, weight)]
    print(f"  {weight:>4} kg → {fee:,}원")

print()
print("== 구간 매핑 2: 점수 → 등급 (하한 '이상' → bisect_right) ==")
cutoffs = [60, 70, 80, 90]
grades = "FDCBA"
for score in [33, 60, 89, 90, 100]:
    print(f"  {score:>3}점 → {grades[bisect.bisect_right(cutoffs, score)]}")

print()
print("== 위치는 곧 '더 작은 값의 개수' ==")
sorted_amounts = sorted(amount for _, _, amount in orders)
print("정렬된 금액:", sorted_amounts)
print("59000 보다 작은 주문 수:", bisect.bisect_left(sorted_amounts, 59000))
print("59000 이하인 주문 수:", bisect.bisect_right(sorted_amounts, 59000))

print()
print("== insort: 정렬 상태를 유지하며 삽입 ==")
bisect.insort(sorted_amounts, 100000)
print(sorted_amounts)

print()
print("== 정렬되지 않은 리스트에 쓰면 조용히 틀립니다 ==")
unsorted = [20, 2, 10, 5]
print("bisect_left([20, 2, 10, 5], 7.5) =", bisect.bisect_left(unsorted, 7.5), "← 의미 없는 값")
