"""예제 2: 타입 힌트 — 실행은 막지 않지만, 도구가 버그를 미리 찾게 해 준다

1) 타입 힌트는 실행 중에 검사되지 않는다는 것을 확인하고
2) 같은 코드를 타입 검사기(mypy)에 넣어, 실행해 보기 전에 버그 세 개를 찾게 합니다.
"""
import subprocess
import sys
import textwrap
from enum import StrEnum
from pathlib import Path
from typing import Literal


# ---- 1) 힌트는 '메모'다 — 실행 시점에는 아무도 검사하지 않는다
def fee_for(weight_kg: float) -> int:
    return 3000 if weight_kg <= 5 else 5000


print("=== 1) 힌트는 강제되지 않는다 ===")
print("fee_for(3)      =", fee_for(3))
try:
    print("fee_for('3')    =", fee_for("3"))     # type: ignore[arg-type]
except TypeError as e:
    print("fee_for('3')    → 실행해 봐야 TypeError:", e)

# ---- 2) Optional: 값이 없을 수도 있다는 것을 타입에 적는다
print("\n=== 2) str | None ===")


def find_driver(order_id: str, assignments: dict[str, str]) -> str | None:
    return assignments.get(order_id)          # 없으면 None


assign = {"HB-3002": "D11"}
d = find_driver("HB-9999", assign)
print("배정 기사:", d)
print("None 검사 후에만 문자열로 쓴다:", d.upper() if d is not None else "(미배정)")

# ---- 3) Literal 과 StrEnum: 허용된 값만
print("\n=== 3) Literal / StrEnum ===")
Region = Literal["서울", "경기", "인천", "부산", "대구", "광주", "제주"]


class Status(StrEnum):
    RECEIVED = "RECEIVED"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"


print("Status('FAILED')        :", repr(Status("FAILED")))
print("문자열과 비교 가능       :", Status.FAILED == "FAILED")
try:
    Status("DELIVERD")                         # 오타
except ValueError as e:
    print("없는 값                 :", e)
print("허용 값 목록            :", [s.value for s in Status])

# ---- 4) 타입 검사기에게 버그를 찾게 하기
print("\n=== 4) mypy 로 실행 전에 버그 찾기 ===")
buggy = textwrap.dedent('''
    from dataclasses import dataclass

    @dataclass
    class Order:
        order_id: str
        amount: int
        memo: str | None = None

    def total(orders: list[Order]) -> int:
        return sum(o.ammount for o in orders)          # 버그 1: 오타

    def memo_length(o: Order) -> int:
        return len(o.memo)                             # 버그 2: memo 가 None 일 수 있다

    total([Order("HB-3001", "290000")])                # 버그 3: 금액을 문자열로
''')
Path("buggy_orders.py").write_text(buggy, encoding="utf-8")
result = subprocess.run(
    [sys.executable, "-m", "mypy", "--no-incremental", "--no-error-summary", "buggy_orders.py"],
    capture_output=True, text=True,
)
for line in result.stdout.splitlines():
    print(" ", line)
print("이 파일은 한 번도 실행하지 않았습니다. 세 버그 모두 실행 전에 찾았습니다.")
Path("buggy_orders.py").unlink()
