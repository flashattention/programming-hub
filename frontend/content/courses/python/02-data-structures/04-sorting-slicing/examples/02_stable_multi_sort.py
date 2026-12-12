# 안정 정렬과 여러 기준 정렬
from operator import itemgetter

orders = [
    ("A1", "서울", 59000),
    ("A2", "부산", 4500),
    ("A3", "서울", 289000),
    ("A4", "부산", 59000),
    ("A5", "대구", 120000),
    ("A6", "서울", 4500),
]

print("== 안정 정렬: 기준이 같으면 원래 순서 유지 ==")
by_amount = sorted(orders, key=itemgetter(2))
print([order_id for order_id, _, _ in by_amount])
print("  4500 원인 A2, A6 과 59000 원인 A1, A4 가 원래 순서대로 나옵니다")
by_amount_desc = sorted(orders, key=itemgetter(2), reverse=True)
print([order_id for order_id, _, _ in by_amount_desc])
print("  reverse=True 여도 동률끼리의 순서는 뒤집히지 않습니다 (A1 → A4, A2 → A6)")

print()
print("== 목표: 지역 오름차순, 같은 지역 안에서는 금액 내림차순 ==")
print("① 덜 중요한 기준(금액 내림차순)을 먼저")
step1 = sorted(orders, key=itemgetter(2), reverse=True)
for order in step1:
    print("  ", order)
print("② 가장 중요한 기준(지역 오름차순)을 마지막에")
result = sorted(step1, key=itemgetter(1))
for order in result:
    print("  ", order)

print()
print("== 순서를 바꾸면 틀립니다 ==")
wrong = sorted(sorted(orders, key=itemgetter(1)), key=itemgetter(2), reverse=True)
for order in wrong:
    print("  ", order)
print("  마지막에 한 정렬(금액)이 최우선 기준이 되어 지역이 흩어졌습니다")

print()
print("== 방향이 모두 같으면 튜플 키 한 번으로 충분합니다 ==")
same_direction = sorted(orders, key=itemgetter(1, 2))  # 지역 오름차순, 금액 오름차순
for order in same_direction:
    print("  ", order)

print()
print("== 튜플은 첫 항목부터 차례로 비교합니다 ==")
print("('부산', 59000) < ('서울', 4500) :", ("부산", 59000) < ("서울", 4500))
print("('서울', 4500) < ('서울', 59000):", ("서울", 4500) < ("서울", 59000))

print()
print("== 동률 깨기: 유일한 값을 마지막 기준으로 ==")
# 금액 내림차순, 금액이 같으면 주문 번호 오름차순으로 순서를 확정
deterministic = sorted(sorted(orders, key=itemgetter(0)), key=itemgetter(2), reverse=True)
print([order_id for order_id, _, _ in deterministic])

print()
print("== sort() 로 제자리에서 두 번 정렬해도 같습니다 ==")
working = orders.copy()  # 원본을 보존하려고 복사
working.sort(key=itemgetter(2), reverse=True)
working.sort(key=itemgetter(1))
print("결과가 같은가:", working == result)

print()
print("== 슬라이싱: 정렬 결과에서 구간 꺼내기 ==")
ranked = sorted(orders, key=itemgetter(2), reverse=True)
ids = [order_id for order_id, _, _ in ranked]
print("전체   :", ids)
print("상위 3 :", ids[:3])
print("하위 2 :", ids[-2:])
print("범위 밖:", ids[4:100], "← 오류 없이 있는 만큼만")
page_size = 4
for page in [1, 2, 3]:
    print(f"{page}쪽    :", ids[(page - 1) * page_size : page * page_size])
