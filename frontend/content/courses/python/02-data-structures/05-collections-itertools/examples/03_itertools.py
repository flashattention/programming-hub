# itertools: chain, product, batched, groupby 와 그 밖의 부품
from itertools import accumulate, batched, chain, combinations, groupby, islice, pairwise, product, zip_longest
from operator import itemgetter

print("== 결과는 이터레이터: 한 번만 순회할 수 있습니다 ==")
it = chain(["A1", "A2"], ["B1"])
print("그대로 출력:", it)
print("첫 번째 list():", list(it))
print("두 번째 list():", list(it), "← 이미 소진")

print()
print("== chain: 이어 붙이기 ==")
morning, afternoon = ["A1", "A2"], ["B1"]
print(list(chain(morning, afternoon, ["C1"])))
pages = [["A1", "A2"], ["B1"], [], ["C1", "C2"]]
print("from_iterable:", list(chain.from_iterable(pages)))

print()
print("== product: 모든 조합 (중첩 for 와 같은 순서) ==")
sizes, colors = ["S", "M"], ["black", "white", "navy"]
print(list(product(sizes, colors)))
print("세 묶음도 들여쓰기 없이:", len(list(product(sizes, colors, ["면", "린넨"]))), "가지")

print()
print("== batched: n개씩 끊기 (마지막은 남은 만큼) ==")
order_ids = [f"A{n}" for n in range(1, 8)]
for number, batch in enumerate(batched(order_ids, 3), start=1):
    print(f"  {number}번째 전송: {batch}")

print()
print("== groupby: '연속된' 같은 값끼리 ==")
actions = ["view", "view", "cart", "view", "buy", "buy"]
runs = [(action, len(list(group))) for action, group in groupby(actions)]
print(runs, "← view 가 두 조각으로 나뉩니다")

print()
print("== 연속 구간 활용: 최대 연속 실패 횟수 ==")
results = ["ok", "fail", "fail", "ok", "fail", "fail", "fail", "ok"]
longest_fail = max((len(list(group)) for status, group in groupby(results) if status == "fail"), default=0)
print("최대 연속 실패:", longest_fail)

print()
print("== 전체를 키별로 묶으려면: 먼저 정렬 ==")
orders = [("A1", "서울", 59000), ("A2", "부산", 4500), ("A3", "서울", 289000), ("A4", "부산", 59000)]
print("정렬하지 않으면:")
for region, group in groupby(orders, key=itemgetter(1)):
    print(f"  {region}: {[order_id for order_id, _, _ in group]}")
print("정렬한 뒤:")
for region, group in groupby(sorted(orders, key=itemgetter(1)), key=itemgetter(1)):
    group = list(group)  # 다음 묶음으로 넘어가기 전에 받아 둡니다
    print(f"  {region}: {[order_id for order_id, _, _ in group]} 합계 {sum(amount for _, _, amount in group):,}")

print()
print("== 그 밖의 부품 ==")
daily_sales = [120, 80, 200, 150]
print("accumulate (누적 합)  :", list(accumulate(daily_sales)))
print("pairwise (이웃한 쌍)  :", list(pairwise(daily_sales)))
print("전일 대비 증감        :", [today - yesterday for yesterday, today in pairwise(daily_sales)])
print("islice (앞의 2개만)   :", list(islice(daily_sales, 2)))
print("combinations (2개 조합):", list(combinations(["kim", "lee", "park"], 2)))
print("zip_longest           :", list(zip_longest(["A1", "A2", "A3"], ["paid"], fillvalue="unknown")))

print()
print("== 조립: 여러 창고의 재고를 이어서, 50건씩 끊어 보내기 ==")
warehouses = [[f"S{n}" for n in range(1, 61)], [f"B{n}" for n in range(1, 46)]]
for batch in batched(chain.from_iterable(warehouses), 50):
    print(f"  {len(batch)}건 전송: {batch[0]} … {batch[-1]}")
