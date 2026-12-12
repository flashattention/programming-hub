# deque 와 namedtuple
import time
from collections import deque, namedtuple
from operator import attrgetter

print("== deque: 양 끝에서 넣고 빼기 ==")
queue = deque(["A1", "A2"])
queue.append("A3")
print("append('A3')     :", queue)
first = queue.popleft()
print("popleft() →", first, ":", queue)
queue.appendleft("A0")
print("appendleft('A0') :", queue)
last = queue.pop()
print("pop() →", last, "     :", queue)

print()
print("== 대기열(FIFO): 먼저 온 주문부터 처리 ==")
waiting = deque(["A1", "A2", "A3"])
while waiting:  # 비어 있지 않은 동안
    order_id = waiting.popleft()
    print(f"  {order_id} 처리 / 남은 대기: {list(waiting)}")

print()
print("== maxlen: 최근 N개만 유지 ==")
recent = deque(maxlen=3)
for action in ["view", "cart", "view", "buy", "view"]:
    recent.append(action)
    print(f"  {action:<5} 추가 → {list(recent)}")
print("한 번에 만들기:", deque(["a", "b", "c", "d", "e"], maxlen=2))

print()
print("== 이동 평균: 직전 3회 응답 시간 ==")
window = deque(maxlen=3)
for ms in [120, 80, 200, 150, 90]:
    window.append(ms)
    print(f"  {ms:>3} ms → 최근 {len(window)}회 평균 {sum(window) / len(window):.1f}")

print()
print("== 맨 앞에서 꺼내기: 리스트 pop(0) vs deque popleft() ==")
n = 30_000
as_list = list(range(n))
start = time.perf_counter()
while as_list:
    as_list.pop(0)  # 매번 나머지 전체를 한 칸씩 당깁니다
list_time = time.perf_counter() - start
as_deque = deque(range(n))
start = time.perf_counter()
while as_deque:
    as_deque.popleft()
deque_time = time.perf_counter() - start
print(f"리스트: {list_time * 1000:.1f} ms / deque: {deque_time * 1000:.1f} ms")

print()
print("== namedtuple: 이름으로 꺼내는 튜플 ==")
Order = namedtuple("Order", ["id", "customer", "amount"])
order = Order("A1", "kim", 59000)
print(order)
print("이름으로:", order.amount, "/ 인덱스로:", order[2], "/ 튜플인가:", isinstance(order, tuple))
order_id, customer, amount = order
print("언패킹:", order_id, customer, amount)

print()
print("== 불변: 바꾸려면 _replace 로 새 레코드를 ==")
try:
    order.amount = 49000
except AttributeError as error:
    print("AttributeError:", error)
discounted = order._replace(amount=49000)
print("원본:", order.amount, "/ 새 레코드:", discounted.amount)
print("딕셔너리로:", order._asdict())
print("필드 이름:", Order._fields)

print()
print("== 표의 행을 레코드로: Order(*row) ==")
rows = [("A1", "kim", 59000), ("A2", "lee", 4500), ("A3", "park", 289000)]
orders = [Order(*row) for row in rows]
biggest = max(orders, key=attrgetter("amount"))  # itemgetter 의 속성 버전
print("최대 주문:", biggest.id, biggest.customer, f"{biggest.amount:,}원")
print("금액순 고객:", [o.customer for o in sorted(orders, key=attrgetter("amount"))])
print("합계:", sum(o.amount for o in orders))

print()
print("== 해시 가능하므로 딕셔너리 키·집합 원소가 됩니다 ==")
Point = namedtuple("Point", ["lat", "lng"])
stores = {Point(37.5, 127.0): "서울점", Point(35.1, 129.0): "부산점"}
print(stores[Point(37.5, 127.0)])
