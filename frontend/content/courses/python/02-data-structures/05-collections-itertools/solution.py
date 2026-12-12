# 정답: 행동 로그 분석과 주문 데이터 가공

from collections import Counter, defaultdict, deque, namedtuple
from itertools import batched, chain, groupby, product
from operator import attrgetter

LOGS = [
    [
        ("kim", "view", 120),
        ("kim", "view", 80),
        ("lee", "cart", 200),
        ("kim", "cart", 150),
        ("lee", "view", 90),
        ("lee", "view", 110),
        ("lee", "buy", 300),
        ("kim", "view", 70),
    ],
    [
        ("park", "buy", 500),
        ("park", "buy", 450),
        ("choi", "view", 60),
        ("park", "buy", 520),
        ("choi", "cart", 140),
        ("choi", "cart", 100),
    ],
]
ORDER_IDS = ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10"]
SIZES = ["S", "M"]
COLORS = ["black", "white", "navy"]
PAGES = [["A1", "A2"], ["B1"], [], ["C1", "C2", "C3"]]
ROWS = [("A1", "kim", 59000), ("A2", "lee", 4500), ("A3", "park", 289000)]

# ---- [A]
results = []
for events in LOGS:
    actions = [action for _, action, _ in events]

    # 세기: Counter 에 묶음을 넘기고 most_common 으로 상위 n개
    top2 = Counter(actions).most_common(2)

    # 묶기: 없는 키는 빈 리스트로 자동 생성. 내보낼 때는 보통 딕셔너리로 바꿉니다.
    grouped = defaultdict(list)
    for user, _, ms in events:
        grouped[user].append(ms)
    ms_by_user = dict(grouped)

    # 최근 N개: maxlen 을 넘으면 오래된 것부터 밀려납니다.
    recent3 = list(deque(actions, maxlen=3))

    # 연속 구간: groupby 는 연속된 같은 값만 묶습니다. 묶음도 이터레이터라 list 로 받아 길이를 셉니다.
    runs = [(action, len(list(group))) for action, group in groupby(actions)]

    results.append((top2, ms_by_user, recent3, runs))

# ---- [B] itertools 의 결과는 이터레이터 → list() 로 확정
batches = list(batched(ORDER_IDS, 4))
variants = list(product(SIZES, COLORS))
flat = list(chain.from_iterable(PAGES))

# ---- [C]
Order = namedtuple("Order", ["id", "customer", "amount"])
orders = [Order(*row) for row in ROWS]  # 행을 풀어 넣어 레코드로
biggest_customer = max(orders, key=attrgetter("amount")).customer
total_amount = sum(order.amount for order in orders)

print("로그별 결과:")
for result in results:
    print("  ", result)
print("묶음:", batches)
print("조합:", variants)
print("펼친 목록:", flat)
print("주문:", orders, "/ 최대 주문 고객:", biggest_customer, "/ 합계:", total_amount)

# ---- 자가 채점 (이 아래는 수정하지 마세요)
r0, r1 = results
assert r0[0] == [("view", 5), ("cart", 2)], "A: top2 는 Counter(actions).most_common(2) 입니다"
assert r0[1] == {"kim": [120, 80, 150, 70], "lee": [200, 90, 110, 300]}, "A: ms_by_user 는 defaultdict(list) 에 사용자별로 ms 를 append 합니다"
assert r0[2] == ["view", "buy", "view"] and type(r0[2]) is list, "A: recent3 는 list(deque(actions, maxlen=3)) 입니다"
assert r0[3] == [("view", 2), ("cart", 2), ("view", 2), ("buy", 1), ("view", 1)], "A: runs 는 [(action, len(list(group))) for action, group in groupby(actions)] 입니다 (정렬하지 않습니다)"
assert r1[0] == [("buy", 3), ("cart", 2)], "A: 두 번째 로그의 top2 가 다릅니다"
assert r1[1] == {"park": [500, 450, 520], "choi": [60, 140, 100]}, "A: 두 번째 로그의 ms_by_user 가 다릅니다. 로그마다 새로 만들었는지 확인하세요"
assert r1[2] == ["buy", "cart", "cart"], "A: 두 번째 로그의 recent3 가 다릅니다"
assert r1[3] == [("buy", 2), ("view", 1), ("buy", 1), ("cart", 2)], "A: 두 번째 로그의 runs 가 다릅니다"

assert batches == [("A1", "A2", "A3", "A4"), ("A5", "A6", "A7", "A8"), ("A9", "A10")], "B: batches 는 list(batched(ORDER_IDS, 4)) 입니다"
assert variants == [("S", "black"), ("S", "white"), ("S", "navy"), ("M", "black"), ("M", "white"), ("M", "navy")], "B: variants 는 list(product(SIZES, COLORS)) 입니다"
assert flat == ["A1", "A2", "B1", "C1", "C2", "C3"], "B: flat 은 list(chain.from_iterable(PAGES)) 입니다"

assert Order is not None and getattr(Order, "_fields", None) == ("id", "customer", "amount"), 'C: Order = namedtuple("Order", ["id", "customer", "amount"]) 로 만드세요'
assert len(orders) == 3 and all(isinstance(o, Order) for o in orders), "C: orders 는 [Order(*row) for row in ROWS] 입니다"
assert orders[1].customer == "lee" and orders[2].amount == 289000, "C: Order 의 필드 순서는 id, customer, amount 입니다"
assert biggest_customer == "park", "C: biggest_customer 는 금액이 가장 큰 주문의 customer 입니다"
assert total_amount == 352500, "C: total_amount 는 sum(order.amount for order in orders) 입니다"
print("✅ 모든 테스트 통과!")
