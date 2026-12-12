"""예제 3: 예외 — 나쁜 한 줄 때문에 전체가 죽지 않게

같은 데이터를 세 가지 방식으로 처리해 비교합니다.
  A. 아무 방어 없이        → 나쁜 줄에서 전체가 멈춘다
  B. except: pass          → 멈추지는 않지만 무엇이 빠졌는지 아무도 모른다
  C. 줄 단위 격리(quarantine) → 좋은 줄은 처리하고, 나쁜 줄은 이유와 함께 따로 모은다
"""
from datetime import date

raw_amounts = [("HB-3001", "290,000"), ("HB-3012", "확인중"), ("HB-3003", "90000원"), ("HB-3021", ""), ("HB-3004", "440000")]


def parse_amount(text: str) -> int:
    cleaned = text.replace(",", "").replace("원", "").strip()
    if not cleaned:
        raise ValueError("금액이 비어 있음")              # 우리가 직접 예외를 일으킨다
    return int(cleaned)                                  # 숫자가 아니면 int() 가 ValueError


# ---- A. 방어 없음
print("=== A) 방어 없음 ===")
total = 0
try:
    for oid, text in raw_amounts:
        total += parse_amount(text)
        print(f"  {oid} 처리")
except ValueError as e:
    print(f"  !! 여기서 전체 중단: {e}")
print("  합계:", total, "← 뒤의 HB-3004 는 처리조차 안 됐다")

# ---- B. 조용히 삼키기 (하지 말 것)
print("\n=== B) except: pass ===")
total = 0
for oid, text in raw_amounts:
    try:
        total += parse_amount(text)
    except Exception:
        pass
print("  합계:", total, "← 숫자는 나오지만 2건이 빠졌다는 사실이 사라졌다")

# ---- C. 줄 단위 격리
print("\n=== C) 줄 단위 격리 ===")
total = 0
rejects = []
for oid, text in raw_amounts:
    try:
        amount = parse_amount(text)
    except ValueError as e:
        rejects.append({"order_id": oid, "raw": text, "error": str(e)})
        continue                                         # 이 줄만 건너뛴다
    else:
        total += amount                                  # 예외가 없을 때만 실행
print(f"  합계: {total:,} (정상 {len(raw_amounts) - len(rejects)}건)")
for r in rejects:
    print(f"  격리: {r}")

# ---- D. 예외의 종류를 구분해 잡기
print("\n=== D) 예외 종류 ===")
samples = [
    ("int('확인중')", lambda: int("확인중")),
    ("{}['amount']", lambda: {}["amount"]),
    ("None.upper()", lambda: None.upper()),
    ("date(2026, 13, 14)", lambda: date(2026, 13, 14)),
    ("open('없는파일.csv')", lambda: open("없는파일.csv")),
    ("290000 / 0", lambda: 290000 / 0),
]
for label, fn in samples:
    try:
        fn()
    except Exception as e:
        print(f"  {label:22} → {type(e).__name__}: {e}")

# ---- E. finally: 성공하든 실패하든 반드시
print("\n=== E) finally ===")
for text in ["45000", "abc"]:
    try:
        print("  시도:", parse_amount(text))
    except ValueError as e:
        print("  실패:", e)
    finally:
        print("  (항상 실행: 처리 건수 기록, 연결 닫기 등)")

# ---- F. raise ... from: 맥락을 덧붙여 다시 던지기
print("\n=== F) 맥락 덧붙이기 ===")


def load_row(line_no: int, oid: str, text: str) -> int:
    try:
        return parse_amount(text)
    except ValueError as e:
        raise ValueError(f"{line_no}번째 줄 {oid}: {e}") from e


try:
    load_row(14, "HB-3012", "확인중")
except ValueError as e:
    print("  받은 메시지:", e)
    print("  원래 원인  :", repr(e.__cause__))
