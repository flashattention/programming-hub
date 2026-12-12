"""예제 1: match로 이벤트·상태 분해하기"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Paid:
    transaction_id: str
    amount: int


@dataclass(frozen=True)
class Pending:
    retry_count: int


def describe(event: dict) -> str:
    match event:
        case {"type": "order", "status": "paid", "amount": amount} if amount > 0:
            return f"결제 완료 {amount}"
        case {"type": "order", "status": status}:
            return f"주문 상태 {status}"
        case {"type": "refund"}:
            return "환불"
        case _:
            return "알 수 없음"


def state_text(state: Paid | Pending) -> str:
    match state:
        case Paid(amount=amount) if amount > 0:
            return f"결제됨 {amount}"
        case Paid():
            return "금액 오류"
        case Pending(retry_count=n):
            return f"대기 {n}회"


print(describe({"type": "order", "status": "paid", "amount": 1000}))
print(describe({"type": "order", "status": "pending"}))
print(describe({"type": "refund"}))
print(describe({"type": "unknown"}))

print(state_text(Paid("tx-1", 2500)))
print(state_text(Paid("tx-2", 0)))
print(state_text(Pending(3)))

match [1, 2, 3]:
    case [first, *rest]:
        print("first:", first, "rest:", rest)
match {"a": 1, "b": 2}:
    case {"a": a, **others}:
        print("a:", a, "others:", others)
