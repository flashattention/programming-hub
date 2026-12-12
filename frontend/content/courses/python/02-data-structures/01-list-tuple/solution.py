# 정답: 장바구니 정산과 복사 버그 고치기

import copy

CARTS = [
    [("키보드", 59000, 1), ("마우스", 25000, 2), ("모니터", 289000, 1), ("케이블", 4500, 3)],
    [("노트", 3000, 10), ("펜", 1200, 5)],
    [],
]

# ---- [A] 누적 변수는 장바구니마다 새로 초기화합니다(바깥 for 의 안쪽).
summaries = []
for cart in CARTS:
    names = []
    total = 0
    top = None
    for name, unit_price, quantity in cart:  # 레코드 튜플을 언패킹
        names.append(name)
        total += unit_price * quantity
        if top is None or unit_price > top[1]:
            top = (name, unit_price)
    summaries.append((names, total, top))

# ---- [B-1] = 는 별칭을 만들 뿐입니다. copy() 로 독립된 리스트를 만듭니다.
default_steps = ["포장", "송장 출력"]
gift_steps = default_steps.copy()
gift_steps.append("선물 포장")

# ---- [B-2] 얕은 복사는 안쪽 리스트를 공유합니다. 중첩 구조는 deepcopy.
shelves = [["A1", "A2"], ["B1"]]
backup = copy.deepcopy(shelves)
shelves[0].append("A3")
shelves.append(["C1"])

# ---- [B-3] [..] * 2 는 같은 리스트를 두 번 넣습니다. 행마다 새로 만듭니다.
stock_grid = []
for _ in range(2):
    stock_grid.append([0] * 3)
stock_grid[0][1] = 5

# ---- [C-1] reverse() 는 제자리에서 뒤집고 None 을 돌려줍니다. 슬라이스는 새 리스트를 만듭니다.
history = ["접수", "결제", "포장", "배송"]
latest_first = history[::-1]

# ---- [C-2] 언패킹
record = ("ORD-417", "김민지", 77000)
order_id, customer, amount = record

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
