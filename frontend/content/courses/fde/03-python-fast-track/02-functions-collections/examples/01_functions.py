"""예제 1: 함수 — 같은 일을 두 번 하게 되면 이름을 붙인다

배송 로그 한 줄을 해석하는 일을 함수로 묶고, 인자·기본값·반환값을 살펴봅니다.
"""


# ---- 1) 가장 단순한 함수: 입력 → 출력
def parse_amount(text: str) -> int:
    """'290,000원' 같은 금액 문자열을 정수(원)로 바꾼다."""
    return int(text.strip().replace(",", "").replace("원", "") or 0)


print("=== 1) 함수 호출 ===")
print(parse_amount("290,000원"), parse_amount(" 45000 "), parse_amount(""))


# ---- 2) 로그 한 줄 → 딕셔너리 (키=값 조각을 이름으로 꺼낼 수 있게)
def parse_log_line(line: str) -> dict:
    """'키=값' 조각들을 딕셔너리로. 날짜·시각·수준은 따로 넣는다."""
    parts = line.split()
    record = {"date": parts[0], "time": parts[1], "level": parts[2]}
    for part in parts[3:]:
        if "=" in part:
            key, value = part.split("=", 1)     # 첫 번째 = 에서만 자른다
            record[key] = value
    return record


line = "2026-04-13 08:20:13 ERROR delivery order=HB-3002 driver=D11 region=부산 status=FAILED reason=수취거부 ms=388"
rec = parse_log_line(line)
print("\n=== 2) 로그 한 줄 → dict ===")
print(rec)
print("주문:", rec["order"], "/ 사유:", rec.get("reason"), "/ 없는 키:", rec.get("proof", "(없음)"))


# ---- 3) 기본값 인자와 키워드 인자
def shipping_fee(weight_kg: float, region: str = "서울", express: bool = False) -> int:
    fee = 3000 if weight_kg <= 5 else 5000 if weight_kg <= 20 else 8000
    if region == "제주":
        fee += 3000
    if express:
        fee *= 2
    return fee


print("\n=== 3) 기본값과 키워드 인자 ===")
print("shipping_fee(3)                        =", shipping_fee(3))
print("shipping_fee(3, '제주')                =", shipping_fee(3, "제주"))
print("shipping_fee(3, express=True)          =", shipping_fee(3, express=True))
print("shipping_fee(region='제주', weight_kg=25) =", shipping_fee(region="제주", weight_kg=25))


# ---- 4) 여러 값 돌려주기 = 튜플 하나 돌려주기
def split_order_id(order_id: str) -> tuple[str, int]:
    prefix, number = order_id.split("-")
    return prefix, int(number)


print("\n=== 4) 여러 값 반환 ===")
prefix, number = split_order_id("HB-3002")      # 튜플 언패킹
print(f"{prefix=} {number=}")


# ---- 5) return 을 잊으면 None
def count_failed_bad(lines):
    n = sum(1 for ln in lines if "FAILED" in ln)
    # return n  ← 빠뜨렸다


print("\n=== 5) return 을 잊으면 ===")
print("count_failed_bad(...) =", count_failed_bad(["status=FAILED", "status=DELIVERED"]))


# ---- 6) 가변 기본값의 함정
def add_tag_bad(tag, tags=[]):          # 기본값 리스트는 함수가 만들어질 때 '한 번만' 생긴다
    tags.append(tag)
    return tags


def add_tag_good(tag, tags=None):       # 관용구: None 을 기본값으로, 안에서 새로 만든다
    if tags is None:
        tags = []
    tags.append(tag)
    return tags


print("\n=== 6) 가변 기본값의 함정 ===")
print("bad  HB-3001 →", add_tag_bad("긴급"))
print("bad  HB-3002 →", add_tag_bad("파손주의"), "← 앞 주문의 태그가 따라왔다")
print("good HB-3001 →", add_tag_good("긴급"))
print("good HB-3002 →", add_tag_good("파손주의"))
