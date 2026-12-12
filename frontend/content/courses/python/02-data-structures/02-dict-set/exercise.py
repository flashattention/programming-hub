# 실습: 이틀 치 주문 집계와 고객 비교
#
# DAYS 에는 이틀 치 주문이 들어 있습니다. 주문 하나는 딕셔너리이고,
# "coupon" 키는 없을 수도 있고, 있어도 값이 None 일 수 있습니다.
#
# [A] 아래 for 문은 하루에 한 번씩 실행됩니다. 하루치 주문(orders)에 대해 다음을 구해
#     reports 에 (spend, ids_by_category, coupon_users) 튜플로 append 하세요.
#       spend            고객별 구매 합계      {고객: 금액 합계}
#       ids_by_category  카테고리별 주문 번호  {카테고리: [주문 id, …]}  (주문 순서대로)
#       coupon_users     쿠폰을 '실제로' 쓴 고객의 집합 (키가 없거나 값이 None 이면 제외)
#
# [B] reports 를 이용해 다음을 구하세요. (reports[0] 이 1일차, reports[1] 이 2일차)
#       day1_customers / day2_customers  각 날짜에 주문한 고객의 집합
#       returning       이틀 모두 주문한 고객
#       new_customers   2일차에 처음 주문한 고객
#       lost_customers  1일차에만 주문한 고객
#       all_customers   이틀 중 하루라도 주문한 고객
#       top_day1        1일차에 가장 많이 구매한 고객의 이름
#
# [C] PRICES 가격표로 WANTED 의 견적 합계 quote 를 구하세요. 가격표에 없는 상품은 0원입니다.

DAYS = [
    [
        {"id": "A1", "customer": "kim", "category": "전자", "amount": 59000, "coupon": "WELCOME"},
        {"id": "A2", "customer": "lee", "category": "문구", "amount": 4500},
        {"id": "A3", "customer": "kim", "category": "문구", "amount": 12000},
        {"id": "A4", "customer": "park", "category": "전자", "amount": 289000, "coupon": "VIP10"},
        {"id": "A5", "customer": "lee", "category": "전자", "amount": 25000},
    ],
    [
        {"id": "B1", "customer": "lee", "category": "식품", "amount": 18000, "coupon": "SNACK"},
        {"id": "B2", "customer": "choi", "category": "전자", "amount": 99000},
        {"id": "B3", "customer": "choi", "category": "식품", "amount": 7000},
        {"id": "B4", "customer": "kim", "category": "식품", "amount": 31000, "coupon": None},
    ],
]
PRICES = {"키보드": 59000, "마우스": 25000, "모니터": 289000}
WANTED = ["키보드", "태블릿", "마우스"]

# ---- [A]
reports = []
for orders in DAYS:
    spend = {}
    ids_by_category = {}
    coupon_users = set()
    # TODO A: orders 를 돌며 세 값을 채우세요.
    #   힌트: spend[k] = spend.get(k, 0) + …  /  setdefault(k, []).append(…)  /  order.get("coupon")

    # TODO A: (spend, ids_by_category, coupon_users) 를 reports 에 추가하세요.

# ---- [B]
# TODO B: 힌트 — set(딕셔너리) 는 키의 집합을 만듭니다. 집합 연산자 & - | 를 쓰세요.
day1_customers = set()
day2_customers = set()
returning = set()
new_customers = set()
lost_customers = set()
all_customers = set()
top_day1 = None

# ---- [C]
# TODO C
quote = 0

print("리포트:", reports)
print("재방문:", sorted(returning), "/ 신규:", sorted(new_customers), "/ 이탈:", sorted(lost_customers))
print("전체:", sorted(all_customers), "/ 1일차 최다 구매:", top_day1)
print("견적:", quote)

# ---- 자가 채점 (이 아래는 수정하지 마세요)
assert len(reports) == 2, "A: 하루에 하나씩 (spend, ids_by_category, coupon_users) 튜플을 reports 에 append 하세요"
assert reports[0][0] == {"kim": 71000, "lee": 29500, "park": 289000}, "A: 1일차 spend 가 다릅니다. spend[k] = spend.get(k, 0) + amount 패턴을 쓰세요"
assert reports[0][1] == {"전자": ["A1", "A4", "A5"], "문구": ["A2", "A3"]}, "A: 1일차 ids_by_category 가 다릅니다. setdefault(category, []).append(id) 를 쓰세요 (get 은 저장하지 않습니다)"
assert reports[0][2] == {"kim", "park"}, "A: 1일차 coupon_users 는 {'kim', 'park'} 입니다"
assert reports[1][0] == {"lee": 18000, "choi": 106000, "kim": 31000}, "A: 2일차 spend 가 다릅니다. 딕셔너리를 for 문 안(하루마다)에서 새로 만들었는지 확인하세요"
assert reports[1][1] == {"식품": ["B1", "B3", "B4"], "전자": ["B2"]}, "A: 2일차 ids_by_category 가 다릅니다"
assert reports[1][2] == {"lee"}, "A: 2일차 coupon_users 는 {'lee'} 입니다. B4 는 coupon 키는 있지만 값이 None 이므로 쓰지 않은 것입니다"
assert all(type(r[2]) is set for r in reports), "A: coupon_users 는 집합(set)이어야 합니다"

assert day1_customers == {"kim", "lee", "park"} and day2_customers == {"lee", "choi", "kim"}, "B: day1_customers = set(reports[0][0]) 처럼 spend 의 키로 집합을 만드세요"
assert returning == {"kim", "lee"}, "B: returning 은 교집합(&)입니다"
assert new_customers == {"choi"}, "B: new_customers 는 day2 - day1 입니다 (차집합은 순서가 중요합니다)"
assert lost_customers == {"park"}, "B: lost_customers 는 day1 - day2 입니다"
assert all_customers == {"kim", "lee", "park", "choi"}, "B: all_customers 는 합집합(|)입니다"
assert top_day1 == "park", "B: top_day1 은 1일차 spend 의 items() 를 돌며 금액이 가장 큰 고객을 찾으세요"
assert quote == 84000, "C: quote 는 PRICES.get(name, 0) 을 더한 값입니다 (태블릿은 가격표에 없으므로 0원)"
print("✅ 모든 테스트 통과!")
