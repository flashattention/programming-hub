"""예제 1: 값과 타입 — 엑셀에서 온 '글자'를 계산할 수 있는 '숫자'로 바꾸기

한빛물류 화주가 보낸 주문 한 줄을 손으로 옮겨 적었다고 생각해 봅니다.
엑셀·CSV 에서 읽은 값은 겉보기에 숫자여도 전부 문자열(str)입니다.
"""

# ---- 1) 변수와 기본 타입
order_id = "HB-3001"          # 문자열 str
qty = 100                     # 정수 int
unit_price = 2900             # 정수 int (금액은 원 단위 정수로 다룬다)
weight_kg = 12.5              # 실수 float
is_urgent = False             # 불리언 bool
memo = None                   # '값이 없음'을 뜻하는 None

print("=== 1) 변수와 타입 ===")
for name, value in [("order_id", order_id), ("qty", qty), ("weight_kg", weight_kg),
                    ("is_urgent", is_urgent), ("memo", memo)]:
    print(f"{name:10} = {value!r:12} → {type(value).__name__}")

# ---- 2) 숫자 연산
print("\n=== 2) 숫자 연산 ===")
amount = qty * unit_price
print("금액 qty * unit_price  =", amount)
print("박스 수 (한 박스 30개) 105 // 30 =", 105 // 30, "← 몫(정수 나눗셈)")
print("남는 개수            105 % 30  =", 105 % 30, "← 나머지")
print("평균 단가              7 / 2   =", 7 / 2, "← / 는 항상 float")
print("거듭제곱               2 ** 10 =", 2 ** 10)

# ---- 3) 문자열은 숫자가 아니다
print("\n=== 3) 문자열과 숫자 ===")
qty_text = "100"                        # CSV 에서 읽은 값이라고 가정
print('"100" + "20"   =', qty_text + "20", "← 문자열끼리는 이어 붙이기")
print('"100" * 2      =', qty_text * 2, "← 문자열 반복")
print('int("100") + 20 =', int(qty_text) + 20, "← 바꾼 뒤에야 덧셈")

# ---- 4) 지저분한 금액 문자열 정리하기
print("\n=== 4) 금액 문자열 정리 ===")
raw_amounts = ["290,000원", " 45000 ", "1,250,000", "₩9,000"]
for raw in raw_amounts:
    cleaned = raw.strip().replace(",", "").replace("원", "").replace("₩", "")
    print(f"{raw!r:14} → {cleaned!r:10} → {int(cleaned):>9,}원")

# ---- 5) float 의 함정: 돈은 정수로
print("\n=== 5) float 의 함정 ===")
print("0.1 + 0.2        =", 0.1 + 0.2)
print("0.1 + 0.2 == 0.3 ?", 0.1 + 0.2 == 0.3)
vat_float = 0.1 * 3 * 1000           # 부가세율을 float 로 곱하면
print("0.1 * 3 * 1000   =", vat_float, "← 300 이 아니다")
vat_int = 3 * 1000 * 10 // 100        # 정수로만 계산하면 정확하다
print("3 * 1000 * 10 // 100 =", vat_int)
print("round(2.5), round(3.5) =", round(2.5), round(3.5), "← 은행가 반올림(짝수 쪽으로)")

# ---- 6) 참·거짓으로 취급되는 값 (truthiness)
print("\n=== 6) 참/거짓으로 취급되는 값 ===")
for v in [0, 1, "", "부재", None, [], ["HB-3001"]]:
    print(f"bool({v!r:12}) = {bool(v)}")

# ---- 7) None 은 == 가 아니라 is 로 비교
print("\n=== 7) None 검사 ===")
reason = None
print("reason is None :", reason is None)
reason = ""
print("빈 문자열도 None 일까? reason is None :", reason is None, "/ not reason :", not reason)
