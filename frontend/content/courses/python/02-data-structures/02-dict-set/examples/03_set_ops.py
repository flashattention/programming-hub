# 집합: 중복 제거, 빠른 포함 검사, 집합 연산
import time

print("== 중복이 없습니다 ==")
visits = ["kim", "lee", "kim", "park", "lee", "kim"]
unique = set(visits)
print("방문 기록:", len(visits), "건 / 고유 방문자:", len(unique), "명")
print("정렬해서 보기:", sorted(unique))  # 집합은 순서가 없으므로 보여 줄 때는 정렬

print()
print("== 추가와 삭제 ==")
unique.add("choi")
unique.add("kim")  # 이미 있으면 아무 일도 없습니다
unique.discard("lee")
unique.discard("없는 사람")  # discard 는 없어도 조용합니다
print(sorted(unique))

print()
print("== 빈 집합은 set() ==")
print("type({}) =", type({}), "/ type(set()) =", type(set()))

print()
print("== 집합 연산 ==")
yesterday = {"kim", "lee", "park"}
today = {"lee", "choi", "kim"}
print("이틀 연속 방문 (&):", sorted(yesterday & today))
print("오늘 처음 온 고객 (-):", sorted(today - yesterday))
print("오늘 오지 않은 고객 (-):", sorted(yesterday - today))
print("이틀간 전체 (|):", sorted(yesterday | today))
print("하루만 온 고객 (^):", sorted(yesterday ^ today))
print("부분집합인가 (<=):", {"kim"} <= yesterday)

print()
print("== 실전: 두 시스템의 주문 번호 대조 ==")
shop_orders = {"A1", "A2", "A3", "A4", "A5"}
warehouse_orders = {"A1", "A2", "A4", "A9"}
print("창고에 전달되지 않은 주문:", sorted(shop_orders - warehouse_orders))
print("쇼핑몰에 없는데 창고에만 있는 주문:", sorted(warehouse_orders - shop_orders))

print()
print("== 순서를 지키는 중복 제거 ==")
print("list(set(…))           :", sorted(set(visits)), "(원래 순서는 사라짐 — 여기서는 정렬해 표시)")
print("list(dict.fromkeys(…)) :", list(dict.fromkeys(visits)), "(처음 나온 순서 유지)")

print()
print("== 원소도 해시 가능해야 합니다 ==")
pairs = {("서울", "키보드"), ("부산", "키보드"), ("서울", "키보드")}
print("튜플의 집합:", len(pairs), "개")

print()
print("== in 검사 속도: 리스트 vs 집합 ==")
blocked_list = list(range(20_000))
blocked_set = set(blocked_list)
targets = range(19_000, 20_000)  # 리스트의 뒤쪽에 있어 찾기 오래 걸리는 값들

start = time.perf_counter()
hits_list = 0
for t in targets:
    if t in blocked_list:  # 앞에서부터 하나씩 비교
        hits_list += 1
list_time = time.perf_counter() - start

start = time.perf_counter()
hits_set = 0
for t in targets:
    if t in blocked_set:  # 해시로 바로 찾음
        hits_set += 1
set_time = time.perf_counter() - start

print(f"리스트: {list_time * 1000:.1f} ms / 집합: {set_time * 1000:.3f} ms (결과는 같음: {hits_list == hits_set})")
