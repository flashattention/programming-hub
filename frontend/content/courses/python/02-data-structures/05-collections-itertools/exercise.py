# 실습: 행동 로그 분석과 주문 데이터 가공
#
# LOGS 에는 로그가 2개 있고, 이벤트 한 건은 (사용자, 행동, 응답 시간 ms) 튜플입니다.
#
# [A] 아래 for 문은 로그마다 한 번씩 실행됩니다. 로그 하나(events)에 대해 다음을 구하세요.
#       top2        가장 많이 일어난 행동 상위 2개 → [(행동, 횟수), (행동, 횟수)]   (Counter)
#       ms_by_user  사용자별 응답 시간 목록 → {사용자: [ms, …]}                       (defaultdict)
#       recent3     마지막 3개 이벤트의 행동을 시간 순서대로 담은 리스트              (deque, maxlen)
#       runs        같은 행동이 연속된 구간 → [(행동, 연속 횟수), …]                  (groupby)
#
# [B] itertools
#       batches   ORDER_IDS 를 4개씩 끊은 튜플의 리스트                      (batched)
#       variants  SIZES 와 COLORS 의 모든 조합 (size, color) 튜플의 리스트   (product)
#       flat      PAGES 를 한 겹으로 편 리스트                               (chain.from_iterable)
#
# [C] namedtuple
#       Order            필드가 id, customer, amount 인 namedtuple 타입
#       orders           ROWS 의 각 행을 Order 로 바꾼 리스트
#       biggest_customer 금액이 가장 큰 주문의 고객 이름 (order.amount 처럼 이름으로 접근해 보세요)
#       total_amount     모든 주문 금액의 합계

from collections import Counter, defaultdict, deque, namedtuple
from itertools import batched, chain, groupby, product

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
    # TODO A: 아래 네 값을 구하세요.
    #   힌트: actions = [action for _, action, _ in events] 를 먼저 만들어 두면 편합니다.
    top2 = []
    ms_by_user = {}
    recent3 = []
    runs = []
    results.append((top2, ms_by_user, recent3, runs))

# ---- [B]
# TODO B: itertools 의 결과는 이터레이터이므로 list() 로 감싸세요.
batches = []
variants = []
flat = []

# ---- [C]
# TODO C
Order = None
orders = []
biggest_customer = None
total_amount = 0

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
