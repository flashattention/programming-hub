# 실습: 장바구니 정산과 복사 버그 고치기
#
# [A] 장바구니 정산
#   CARTS 에는 장바구니가 3개 들어 있고, 각 장바구니는 (상품명, 단가, 수량) 튜플의 리스트입니다.
#   아래 for 문은 장바구니마다 한 번씩 실행됩니다. 장바구니 하나에 대해 다음을 구해
#   summaries 에 (names, total, top) 튜플로 append 하세요.
#     names  상품명만 순서대로 담은 리스트
#     total  단가 × 수량의 합계
#     top    단가가 가장 높은 상품의 (상품명, 단가) 튜플. 장바구니가 비어 있으면 None
#   (같은 코드가 세 장바구니에 모두 맞아야 하므로 결과를 직접 써넣을 수 없습니다.)
#
# [B] 복사 버그 고치기 — 아래 세 곳은 실행은 되지만 결과가 틀립니다. 원인을 찾아 고치세요.
#   B-1 선물 주문에만 "선물 포장"을 추가했는데 기본 절차(default_steps)까지 바뀝니다.
#   B-2 선반 백업(backup)을 만들어 두었는데, 원본 선반을 고치자 백업도 바뀝니다.
#   B-3 2행 3열 재고표의 한 칸만 5 로 바꿨는데 두 행이 모두 바뀝니다.
#
# [C] 제자리 메서드와 언패킹
#   C-1 latest_first 는 history 를 뒤집은 '새 리스트'여야 하고, history 는 그대로여야 합니다.
#   C-2 record 를 언패킹해 order_id, customer, amount 에 나누어 담으세요.

import copy  # B-2 에서 필요할 수 있습니다

CARTS = [
    [("키보드", 59000, 1), ("마우스", 25000, 2), ("모니터", 289000, 1), ("케이블", 4500, 3)],
    [("노트", 3000, 10), ("펜", 1200, 5)],
    [],
]

# ---- [A]
summaries = []
for cart in CARTS:
    names = []
    total = 0
    top = None
    # TODO A: cart 를 돌며 names, total, top 을 구하세요. (힌트: for name, unit_price, quantity in cart)

    # TODO A: 구한 세 값을 튜플로 묶어 summaries 에 추가하세요.

# ---- [B-1] TODO: gift_steps 가 default_steps 와 독립된 리스트가 되게 고치세요.
default_steps = ["포장", "송장 출력"]
gift_steps = default_steps
gift_steps.append("선물 포장")

# ---- [B-2] TODO: backup 이 안쪽 리스트까지 독립되게 고치세요.
shelves = [["A1", "A2"], ["B1"]]
backup = shelves.copy()
shelves[0].append("A3")
shelves.append(["C1"])

# ---- [B-3] TODO: 행마다 서로 다른 리스트가 되게 stock_grid 를 만드세요. (2행 3열, 모두 0)
stock_grid = [[0] * 3] * 2
stock_grid[0][1] = 5

# ---- [C-1] TODO: history 는 그대로 두고, 뒤집힌 새 리스트를 latest_first 에 담으세요.
history = ["접수", "결제", "포장", "배송"]
latest_first = history.reverse()

# ---- [C-2] TODO: record 를 언패킹하세요.
record = ("ORD-417", "김민지", 77000)
order_id = None
customer = None
amount = None

print("정산:", summaries)
print("기본 절차:", default_steps, "/ 선물 절차:", gift_steps)
print("선반:", shelves, "/ 백업:", backup)
print("재고표:", stock_grid)
print("이력:", history, "/ 최신순:", latest_first)
print("주문:", order_id, customer, amount)

# ---- 자가 채점 (이 아래는 수정하지 마세요)
assert len(summaries) == 3, "A: 장바구니마다 (names, total, top) 튜플을 summaries 에 append 하세요 (총 3개)"
assert all(type(s) is tuple and len(s) == 3 for s in summaries), "A: summaries 의 각 항목은 (names, total, top) 튜플이어야 합니다"
assert summaries[0][0] == ["키보드", "마우스", "모니터", "케이블"], "A: names 에는 상품명만 순서대로 담으세요"
assert summaries[0][1] == 411500, "A: total 은 단가 × 수량의 합계입니다 (첫 장바구니는 411,500)"
assert summaries[0][2] == ("모니터", 289000), "A: top 은 단가가 가장 높은 상품의 (상품명, 단가) 튜플입니다"
assert summaries[1] == (["노트", "펜"], 36000, ("노트", 3000)), "A: 두 번째 장바구니의 결과가 다릅니다. 누적 변수를 for 문 안(장바구니마다)에서 초기화했는지 확인하세요"
assert summaries[2] == ([], 0, None), "A: 빈 장바구니는 ([], 0, None) 이어야 합니다"
assert summaries[0][0] is not summaries[1][0], "A: 장바구니마다 새 names 리스트를 만들어야 합니다"

assert default_steps == ["포장", "송장 출력"], "B-1: default_steps 가 바뀌었습니다. gift_steps 를 .copy() 로 만드세요"
assert gift_steps == ["포장", "송장 출력", "선물 포장"], "B-1: gift_steps 에는 선물 포장이 추가되어 있어야 합니다"
assert backup == [["A1", "A2"], ["B1"]], "B-2: backup 의 안쪽 리스트가 원본과 공유되고 있습니다. copy.deepcopy 를 쓰세요"
assert shelves == [["A1", "A2", "A3"], ["B1"], ["C1"]], "B-2: 원본 shelves 를 고치는 두 줄은 그대로 두세요"
assert stock_grid == [[0, 5, 0], [0, 0, 0]], "B-3: 두 행이 같은 리스트입니다. 행마다 [0] * 3 을 새로 만들어 넣으세요"
assert history == ["접수", "결제", "포장", "배송"], "C-1: history 가 뒤집혔습니다. 원본은 그대로 두고 복사본이나 슬라이스([::-1])를 쓰세요"
assert latest_first == ["배송", "포장", "결제", "접수"], "C-1: reverse() 는 None 을 돌려줍니다. history[::-1] 처럼 새 리스트를 만드세요"
assert (order_id, customer, amount) == ("ORD-417", "김민지", 77000), "C-2: order_id, customer, amount = record 로 언패킹하세요"
print("✅ 모든 테스트 통과!")
