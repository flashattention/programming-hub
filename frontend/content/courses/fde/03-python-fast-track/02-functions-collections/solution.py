"""정답: 한빛물류 주문·배송 데이터 집계 함수 만들기

운영팀장이 매주 엑셀 피벗으로 하던 집계를 함수로 옮깁니다.
각 함수는 '주문 dict 의 list' 나 '로그 줄 list' 를 받습니다. 맨 아래 자가 채점이
아래 샘플뿐 아니라 다른 데이터로도 검사하므로, 샘플에 맞춘 값을 직접 쓰면 통과하지 못합니다.

TODO 1  parse_kv(line) -> dict
        "order=HB-3002 driver=D11 status=FAILED" 처럼 공백으로 나뉜 '키=값' 조각을 dict 로.
        '=' 가 없는 조각(예: delivery)은 건너뜁니다. 값 안에 '=' 가 또 있으면 첫 번째 '=' 에서만 나눕니다.

TODO 2  total_by_shipper(orders) -> dict[str, int]
        화주(shipper)별 금액(amount) 합계. 취소(status == "CANCELLED") 주문은 빼고 더합니다.

TODO 3  failed_by_driver(lines) -> list[tuple[str, int]]
        배송 로그 줄 목록에서 status=FAILED 인 줄만 골라 기사(driver)별 건수를 셉니다.
        결과는 (기사, 건수) 튜플의 list 로, 건수가 많은 순 → 같으면 기사 ID 오름차순.
        (힌트: parse_kv 를 재사용하세요. 셸의 grep | sort | uniq -c | sort -rn 과 같은 일입니다)

TODO 4  top_orders(orders, n=3) -> list[str]
        금액이 큰 순서로 상위 n 개의 주문 ID. 금액이 같으면 주문 ID 의 '숫자' 가 작은 것이 먼저.
        (주의: "HB-10002" 와 "HB-9998" 을 글자로 비교하면 순서가 틀립니다)

TODO 5  dedupe(orders) -> list[dict]
        같은 order_id 가 여러 번 나오면(엑셀 복사·붙여넣기 중복) 처음 나온 것만 남깁니다.
        원래 순서를 지키고, 입력 리스트는 바꾸지 않습니다.

TODO 6  new_regions(today, yesterday) -> list[str]
        두 주문 목록을 받아, 오늘은 배송했는데 어제는 없던 지역(region)을 가나다순 list 로.
"""

SAMPLE_ORDERS = [
    {"order_id": "HB-3001", "shipper": "대성상사", "region": "인천", "amount": 290000, "status": "DELIVERED"},
    {"order_id": "HB-3002", "shipper": "바다수산", "region": "부산", "amount": 84000, "status": "FAILED"},
    {"order_id": "HB-3003", "shipper": "한결가구", "region": "경기", "amount": 1250000, "status": "DELIVERED"},
    {"order_id": "HB-3002", "shipper": "바다수산", "region": "부산", "amount": 84000, "status": "FAILED"},
    {"order_id": "HB-3004", "shipper": "대성상사", "region": "서울", "amount": 174000, "status": "CANCELLED"},
    {"order_id": "HB-3005", "shipper": "오름전자", "region": "제주", "amount": 290000, "status": "SHIPPED"},
]

SAMPLE_LOG = [
    "2026-04-13 08:20:13 ERROR delivery order=HB-3002 driver=D11 region=부산 status=FAILED reason=수취거부",
    "2026-04-13 08:26:29 INFO  delivery order=HB-3003 driver=D07 region=경기 status=DELIVERED",
    "2026-04-13 09:01:09 ERROR delivery order=HB-3007 driver=D11 region=부산 status=FAILED reason=부재",
    "2026-04-13 09:30:02 ERROR delivery order=HB-3009 driver=D03 region=서울 status=FAILED reason=파손",
    "2026-04-13 09:31:40 ERROR wms-sync timeout host=wms01.hanbit.internal",
]


def parse_kv(line: str) -> dict:
    result = {}
    for part in line.split():
        if "=" in part:
            key, value = part.split("=", 1)
            result[key] = value
    return result


def total_by_shipper(orders: list[dict]) -> dict[str, int]:
    totals: dict[str, int] = {}
    for o in orders:
        if o["status"] == "CANCELLED":
            continue
        totals[o["shipper"]] = totals.get(o["shipper"], 0) + o["amount"]
    return totals


def failed_by_driver(lines: list[str]) -> list[tuple[str, int]]:
    counts: dict[str, int] = {}
    for line in lines:
        rec = parse_kv(line)
        if rec.get("status") == "FAILED":
            counts[rec["driver"]] = counts.get(rec["driver"], 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def top_orders(orders: list[dict], n: int = 3) -> list[str]:
    ranked = sorted(orders, key=lambda o: (-o["amount"], int(o["order_id"].split("-")[1])))
    return [o["order_id"] for o in ranked[:n]]


def dedupe(orders: list[dict]) -> list[dict]:
    seen = set()
    result = []
    for o in orders:
        if o["order_id"] in seen:
            continue
        seen.add(o["order_id"])
        result.append(o)
    return result


def new_regions(today: list[dict], yesterday: list[dict]) -> list[str]:
    return sorted({o["region"] for o in today} - {o["region"] for o in yesterday})


print(parse_kv("delivery order=HB-3002 driver=D11 status=FAILED"))
print(total_by_shipper(SAMPLE_ORDERS))
print(failed_by_driver(SAMPLE_LOG))
print(top_orders(SAMPLE_ORDERS))
print([o["order_id"] for o in dedupe(SAMPLE_ORDERS)])

# ---- 자가 채점 (고치지 마세요)
import copy


def _o(oid, shipper="대성상사", region="서울", amount=1000, status="DELIVERED"):
    return {"order_id": oid, "shipper": shipper, "region": region, "amount": amount, "status": status}


kv = parse_kv("delivery order=HB-3002 driver=D11 status=FAILED")
assert kv == {"order": "HB-3002", "driver": "D11", "status": "FAILED"}, f"TODO 1: '=' 가 있는 조각만 dict 로 — 지금 {kv}"
assert parse_kv("note=a=b ms=12") == {"note": "a=b", "ms": "12"}, "TODO 1: split('=', 1) 로 첫 번째 '=' 에서만 나누세요"
assert parse_kv("") == {}, "TODO 1: 빈 줄이면 빈 dict 입니다"

assert total_by_shipper(SAMPLE_ORDERS) == {"대성상사": 290000, "바다수산": 168000, "한결가구": 1250000, "오름전자": 290000}, (
    f"TODO 2: 화주별 합계가 다릅니다 — 지금 {total_by_shipper(SAMPLE_ORDERS)} (CANCELLED 는 빼고, 중복 행은 이 함수에선 그대로 더합니다)"
)
assert total_by_shipper([_o("HB-5001", status="CANCELLED")]) == {}, "TODO 2: 취소 주문만 있으면 빈 dict 입니다"
assert total_by_shipper([]) == {}, "TODO 2: 빈 목록이면 빈 dict 입니다"

assert failed_by_driver(SAMPLE_LOG) == [("D11", 2), ("D03", 1)], f"TODO 3: 지금 {failed_by_driver(SAMPLE_LOG)}"
log2 = [f"x delivery order=HB-{6000 + i} driver={d} status={s}" for i, (d, s) in enumerate(
    [("D07", "FAILED"), ("D02", "FAILED"), ("D07", "DELIVERED"), ("D02", "FAILED"), ("D07", "FAILED"), ("D05", "FAILED")])]
assert failed_by_driver(log2) == [("D02", 2), ("D07", 2), ("D05", 1)], (
    f"TODO 3: 건수가 같으면 기사 ID 오름차순입니다 — 지금 {failed_by_driver(log2)} (key=lambda kv: (-kv[1], kv[0]))"
)
assert failed_by_driver(["x status=DELIVERED driver=D01"]) == [], "TODO 3: 실패가 없으면 빈 list 입니다"

assert top_orders(SAMPLE_ORDERS) == ["HB-3003", "HB-3001", "HB-3005"], f"TODO 4: 지금 {top_orders(SAMPLE_ORDERS)}"
tie = [_o("HB-10002", amount=500), _o("HB-9998", amount=500), _o("HB-3001", amount=100), _o("HB-4000", amount=900)]
assert top_orders(tie, 3) == ["HB-4000", "HB-9998", "HB-10002"], (
    f"TODO 4: 금액이 같으면 주문 ID 의 숫자가 작은 것이 먼저입니다 — 지금 {top_orders(tie, 3)}"
)
assert top_orders(tie, 1) == ["HB-4000"] and top_orders(tie, 10)[-1] == "HB-3001", "TODO 4: n 개만큼만 돌려주세요"

before = copy.deepcopy(SAMPLE_ORDERS)
d = dedupe(SAMPLE_ORDERS)
assert [o["order_id"] for o in d] == ["HB-3001", "HB-3002", "HB-3003", "HB-3004", "HB-3005"], (
    f"TODO 5: 중복을 빼고 처음 순서를 지켜야 합니다 — 지금 {[o['order_id'] for o in d]}"
)
assert SAMPLE_ORDERS == before and d is not SAMPLE_ORDERS, "TODO 5: 입력 리스트를 바꾸지 말고 새 리스트를 돌려주세요"
first = dedupe([_o("HB-5001", amount=1), _o("HB-5001", amount=2)])
assert len(first) == 1 and first[0]["amount"] == 1, "TODO 5: 처음 나온 행을 남기세요"

today = [_o("HB-5001", region="부산"), _o("HB-5002", region="제주"), _o("HB-5003", region="광주"), _o("HB-5004", region="제주")]
yesterday = [_o("HB-5000", region="부산"), _o("HB-5005", region="서울")]
assert new_regions(today, yesterday) == ["광주", "제주"], f"TODO 6: 지금 {new_regions(today, yesterday)} (중복 없이 가나다순)"
assert new_regions(yesterday, today) == ["서울"], "TODO 6: 순서를 바꾸면 결과도 달라야 합니다 (차집합)"
assert new_regions(today, today) == [], "TODO 6: 같은 목록이면 새 지역이 없습니다"
print("✅ 모든 테스트 통과!")
