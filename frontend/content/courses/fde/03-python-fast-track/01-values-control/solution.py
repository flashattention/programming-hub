"""정답: 한빛물류 배송 데이터 다루기 — 값·조건·반복·f-string

운영팀장이 매일 아침 손으로 하던 일 다섯 가지를 코드로 옮깁니다.
함수의 껍데기(def ...)는 이미 만들어 두었습니다. 함수 자체는 다음 강의에서 배우니,
지금은 각 함수의 '안쪽'만 채우세요. 맨 아래 자가 채점이 여러 입력으로 검사합니다.

TODO 1  parse_amount(text)
        엑셀에서 온 금액 문자열을 정수(원)로 바꿉니다.
        - 앞뒤 공백, 쉼표(,), '원', '₩' 를 없앤 뒤 int 로 바꿉니다.  예) " 290,000원 " → 290000
        - 정리하고 나서 빈 문자열이면 0 을 돌려줍니다.                예) "   " → 0

TODO 2  shipping_fee(region, weight_kg)
        기본 배송비: 5kg 이하 3000원, 20kg 이하 5000원, 20kg 초과 8000원.
        지역이 "제주" 이면 3000원을 더합니다.               예) ("제주", 12.5) → 8000

TODO 3  next_action(status, reason)
        - status 가 "DELIVERED" → "완료"
        - status 가 "FAILED" 이고 reason 이 "부재" 또는 "지연" → "재배송"
        - status 가 "FAILED" 인데 그 밖의 사유이거나, status 가 "RETURNED" → "CS"
        - 그 밖의 모든 상태(RECEIVED, SHIPPED, OUT_FOR_DELIVERY ...) → "진행중"

TODO 4  daily_summary(statuses)
        상태 문자열 리스트를 받아 한 줄 요약을 만듭니다. for 로 세고 f-string 으로 만드세요.
        형식: "총 8건 · 완료 5건(62.5%) · 실패 2건 · 진행 1건"
        - 완료 = DELIVERED, 실패 = FAILED 와 RETURNED, 진행 = 나머지
        - 완료율은 소수 첫째 자리까지 퍼센트(:.1%)
        - 리스트가 비어 있으면 "총 0건" 만 돌려줍니다 (0 으로 나누지 않도록!)

TODO 5  retry_waits(max_attempts, cap)
        WMS 동기화 재시도 대기 시간 목록을 while 로 만듭니다.
        1초부터 시작해 매번 2배, 단 cap 초를 넘지 않습니다. 길이는 max_attempts.
        예) retry_waits(6, 30) → [1, 2, 4, 8, 16, 30]
"""


def parse_amount(text: str) -> int:
    cleaned = text.strip().replace(",", "").replace("원", "").replace("₩", "").strip()
    if cleaned == "":
        return 0
    return int(cleaned)


def shipping_fee(region: str, weight_kg: float) -> int:
    if weight_kg <= 5:
        fee = 3000
    elif weight_kg <= 20:
        fee = 5000
    else:
        fee = 8000
    if region == "제주":
        fee += 3000
    return fee


def next_action(status: str, reason: str) -> str:
    if status == "DELIVERED":
        return "완료"
    if status == "FAILED" and (reason == "부재" or reason == "지연"):
        return "재배송"
    if status == "FAILED" or status == "RETURNED":
        return "CS"
    return "진행중"


def daily_summary(statuses: list[str]) -> str:
    total = len(statuses)
    if total == 0:
        return "총 0건"
    done = failed = 0
    for status in statuses:
        if status == "DELIVERED":
            done += 1
        elif status == "FAILED" or status == "RETURNED":
            failed += 1
    pending = total - done - failed
    return f"총 {total}건 · 완료 {done}건({done / total:.1%}) · 실패 {failed}건 · 진행 {pending}건"


def retry_waits(max_attempts: int, cap: int) -> list[int]:
    waits = []
    wait = 1
    while len(waits) < max_attempts:
        waits.append(min(wait, cap))
        wait *= 2
    return waits


print(parse_amount(" 290,000원 "), shipping_fee("제주", 12.5), next_action("FAILED", "부재"))
print(daily_summary(["DELIVERED", "FAILED", "SHIPPED"]))
print(retry_waits(6, 30))

# ---- 자가 채점 (고치지 마세요)
assert parse_amount("290000") == 290000, "TODO 1: 숫자만 있는 문자열은 그대로 int 로 바꿔야 합니다"
assert parse_amount(" 290,000원 ") == 290000, "TODO 1: 공백·쉼표·'원' 을 모두 없앤 뒤 int 로 바꾸세요"
assert parse_amount("₩1,250,000") == 1250000, "TODO 1: '₩' 기호도 없애야 합니다"
assert parse_amount("   ") == 0 and parse_amount("") == 0, "TODO 1: 정리한 결과가 빈 문자열이면 0 을 돌려주세요"
assert isinstance(parse_amount("45,000"), int), "TODO 1: 결과는 int 여야 합니다 (float 나 str 이 아니라)"

assert shipping_fee("서울", 5) == 3000, "TODO 2: 정확히 5kg 은 '5kg 이하' 구간(3000원)입니다"
assert shipping_fee("서울", 5.1) == 5000, "TODO 2: 5kg 초과 20kg 이하는 5000원입니다"
assert shipping_fee("부산", 20) == 5000, "TODO 2: 정확히 20kg 은 5000원 구간입니다"
assert shipping_fee("부산", 20.5) == 8000, "TODO 2: 20kg 초과는 8000원입니다"
assert shipping_fee("제주", 1) == 6000, "TODO 2: 제주는 기본 요금에 3000원을 더합니다"
assert shipping_fee("제주", 25) == 11000, "TODO 2: 제주 추가 요금은 무게 구간과 상관없이 붙습니다"

assert next_action("DELIVERED", "") == "완료", "TODO 3: DELIVERED 는 '완료' 입니다"
assert next_action("FAILED", "부재") == "재배송", "TODO 3: 부재로 실패한 건은 '재배송' 입니다"
assert next_action("FAILED", "지연") == "재배송", "TODO 3: 지연으로 실패한 건도 '재배송' 입니다"
assert next_action("FAILED", "파손") == "CS", "TODO 3: 파손·수취거부 같은 사유는 'CS' 로 넘깁니다"
assert next_action("FAILED", "") == "CS", "TODO 3: 사유가 비어 있는 실패도 사람이 봐야 하므로 'CS' 입니다"
assert next_action("RETURNED", "") == "CS", "TODO 3: RETURNED 는 'CS' 입니다"
assert next_action("OUT_FOR_DELIVERY", "") == "진행중", "TODO 3: 아직 끝나지 않은 상태는 '진행중' 입니다"
assert next_action("SHIPPED", "부재") == "진행중", "TODO 3: status 가 FAILED 가 아니면 reason 은 보지 않습니다"

sample = ["DELIVERED", "DELIVERED", "FAILED", "DELIVERED", "SHIPPED", "RETURNED", "DELIVERED", "DELIVERED"]
assert daily_summary(sample) == "총 8건 · 완료 5건(62.5%) · 실패 2건 · 진행 1건", (
    f"TODO 4: 형식이 다릅니다. 지금 결과: {daily_summary(sample)!r}"
)
assert daily_summary(["DELIVERED", "DELIVERED", "OUT_FOR_DELIVERY"]) == "총 3건 · 완료 2건(66.7%) · 실패 0건 · 진행 1건", (
    "TODO 4: 완료율은 :.1% 서식으로 소수 첫째 자리까지 씁니다 (66.7%)"
)
assert daily_summary([]) == "총 0건", "TODO 4: 빈 리스트는 '총 0건' 만 돌려주세요 (0 으로 나누면 오류가 납니다)"

assert retry_waits(6, 30) == [1, 2, 4, 8, 16, 30], f"TODO 5: 지금 결과 {retry_waits(6, 30)} — 1부터 2배씩, cap 을 넘지 않게"
assert retry_waits(3, 30) == [1, 2, 4], "TODO 5: 목록의 길이는 max_attempts 와 같아야 합니다"
assert retry_waits(5, 5) == [1, 2, 4, 5, 5], "TODO 5: cap 에 닿으면 그 뒤로는 계속 cap 입니다"
assert retry_waits(0, 30) == [], "TODO 5: 재시도 0번이면 빈 리스트입니다"
print("✅ 모든 테스트 통과!")
