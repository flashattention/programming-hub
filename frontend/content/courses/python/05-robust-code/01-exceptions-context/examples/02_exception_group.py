"""예제 2: ExceptionGroup과 except*"""


def process(order_id: str) -> None:
    if order_id == "":
        raise ValueError("빈 주문 ID")
    if not order_id.startswith("HB-"):
        raise TypeError("주문 ID 형식 오류")


errors = []
for oid in ("HB-1", "", "XX-2"):
    try:
        process(oid)
    except Exception as e:
        errors.append(e)

print("모은 오류:", [type(e).__name__ for e in errors])

try:
    raise ExceptionGroup("주문 배치 실패", errors)
except* ValueError as eg:
    print("값 오류 처리:", [str(e) for e in eg.exceptions])
except* TypeError as eg:
    print("타입 오류 처리:", [str(e) for e in eg.exceptions])

# 중첩 그룹 나누기
group = ExceptionGroup("mixed", [ValueError("v"), TypeError("t"), KeyError("k")])
value_group, rest = group.split(ValueError)
print("split:", value_group, rest)
