# 실습: 주문 정렬과 배송비 구간 찾기
#
# BATCHES 에는 주문 묶음이 2개 있고, 주문 한 건은 (주문 id, 고객, 지역, 금액) 튜플입니다.
#
# [A] 아래 for 문은 묶음마다 한 번씩 실행됩니다. 묶음 하나(orders)에 대해 다음을 구하세요.
#     key 에는 itemgetter 를 쓰면 됩니다 (lambda 는 필요 없습니다).
#       by_amount_ids   금액 내림차순으로 정렬한 주문 id 리스트 (금액이 같으면 원래 순서 유지)
#       top3_ids        by_amount_ids 의 상위 3개 (3개보다 적으면 있는 만큼)
#       by_region_ids   지역 오름차순, 같은 지역 안에서는 금액 내림차순으로 정렬한 주문 id 리스트
#                       (힌트: 안정 정렬을 이용해 두 번 정렬합니다. 덜 중요한 기준부터)
#       cheapest_id     금액이 가장 작은 주문의 id (동률이면 먼저 나온 주문)
#       has_big         금액이 100000 이상인 주문이 하나라도 있는가
#       all_positive    모든 주문의 금액이 0 보다 큰가
#     orders 원본의 순서는 바뀌면 안 됩니다 (sorted 를 쓰세요).
#
# [B] 배송비 구간: 무게가 2kg 이하 3000원, 5kg 이하 4000원, 10kg 이하 6000원,
#     20kg 이하 9000원, 그 초과는 15000원입니다.
#       fees_for_weights  WEIGHTS 의 각 무게에 대한 배송비 리스트 (bisect 로 구간을 찾으세요)
#
# [C] 그 밖의 요약
#       names_sorted    NAMES 를 대소문자 구분 없이 정렬한 새 리스트
#       longest_name    NAMES 에서 가장 긴 이름
#       max_refund      REFUNDS(빈 리스트)의 최댓값. 비어 있으면 0
#       below_50000     SORTED_AMOUNTS 에서 50000 보다 작은 값의 개수 (bisect 사용)

import bisect
from operator import itemgetter

BATCHES = [
    [
        ("A1", "kim", "서울", 59000),
        ("A2", "lee", "부산", 4500),
        ("A3", "park", "서울", 289000),
        ("A4", "choi", "부산", 59000),
        ("A5", "jung", "대구", 120000),
        ("A6", "han", "서울", 4500),
    ],
    [
        ("B1", "oh", "부산", 30000),
        ("B2", "seo", "부산", 0),
        ("B3", "moon", "서울", 30000),
    ],
]
ORIGINAL_ORDER = [[order[0] for order in batch] for batch in BATCHES]  # 채점용: 원본 순서 기록

LIMITS = [2, 5, 10, 20]
FEES = [3000, 4000, 6000, 9000, 15000]
WEIGHTS = [0.5, 2, 2.1, 5, 7.5, 20, 31]

NAMES = ["park", "Kim", "alexander", "Lee", "choi"]
REFUNDS = []
SORTED_AMOUNTS = [4500, 4500, 30000, 59000, 59000, 120000, 289000]

# ---- [A]
results = []
for orders in BATCHES:
    # TODO A: 아래 여섯 값을 구하세요.
    by_amount_ids = []
    top3_ids = []
    by_region_ids = []
    cheapest_id = None
    has_big = None
    all_positive = None
    results.append((by_amount_ids, top3_ids, by_region_ids, cheapest_id, has_big, all_positive))

# ---- [B]
# TODO B: 힌트 — FEES[bisect.bisect_left(LIMITS, weight)]
fees_for_weights = []

# ---- [C]
# TODO C
names_sorted = []
longest_name = None
max_refund = None
below_50000 = None

print("묶음별 결과:")
for result in results:
    print("  ", result)
print("배송비:", fees_for_weights)
print("이름순:", names_sorted, "/ 가장 긴 이름:", longest_name)
print("최대 환불액:", max_refund, "/ 5만 원 미만 건수:", below_50000)

# ---- 자가 채점 (이 아래는 수정하지 마세요)
r0, r1 = results
assert r0[0] == ["A3", "A5", "A1", "A4", "A2", "A6"], "A: by_amount_ids 는 sorted(orders, key=itemgetter(3), reverse=True) 의 id 들입니다. 동률(A1·A4, A2·A6)은 원래 순서를 유지해야 합니다"
assert r0[1] == ["A3", "A5", "A1"], "A: top3_ids 는 by_amount_ids[:3] 입니다"
assert r0[2] == ["A5", "A4", "A2", "A3", "A1", "A6"], "A: by_region_ids 는 ① 금액 내림차순으로 정렬한 결과를 ② 지역 오름차순으로 다시 정렬합니다 (순서가 반대면 틀립니다)"
assert r0[3] == "A2", "A: cheapest_id 는 min(orders, key=itemgetter(3)) 의 [0] 입니다"
assert r0[4] is True and r0[5] is True, "A: has_big 은 any(…), all_positive 는 all(…) 로 구합니다"
assert r1[0] == ["B1", "B3", "B2"] and r1[1] == ["B1", "B3", "B2"], "A: 두 번째 묶음의 by_amount_ids / top3_ids 가 다릅니다 (주문이 3건뿐이어도 슬라이스는 안전합니다)"
assert r1[2] == ["B1", "B2", "B3"], "A: 두 번째 묶음의 by_region_ids 가 다릅니다"
assert r1[3] == "B2" and r1[4] is False and r1[5] is False, "A: 두 번째 묶음은 cheapest_id 'B2', has_big False, all_positive False 입니다"
assert [[order[0] for order in batch] for batch in BATCHES] == ORIGINAL_ORDER, "A: BATCHES 원본의 순서가 바뀌었습니다. orders.sort() 대신 sorted(orders, …) 를 쓰세요"

assert fees_for_weights == [3000, 3000, 4000, 4000, 6000, 9000, 15000], "B: 경계값(2, 5, 20)은 '이하' 구간에 속해야 합니다. bisect_right 가 아니라 bisect_left 를 쓰세요"

assert names_sorted == ["alexander", "choi", "Kim", "Lee", "park"], "C: names_sorted 는 sorted(NAMES, key=str.lower) 입니다"
assert NAMES == ["park", "Kim", "alexander", "Lee", "choi"], "C: NAMES 원본은 그대로 두세요"
assert longest_name == "alexander", "C: longest_name 은 max(NAMES, key=len) 입니다"
assert max_refund == 0, "C: 빈 리스트의 max 는 default=0 을 줘야 합니다"
assert below_50000 == 3, "C: below_50000 은 bisect.bisect_left(SORTED_AMOUNTS, 50000) 입니다"
print("✅ 모든 테스트 통과!")
