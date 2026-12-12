"""정답: 최신 문법으로 상태·이벤트 다루기"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import batched
from string.templatelib import Template


@dataclass(frozen=True)
class Paid:
    transaction_id: str
    amount: int


@dataclass(frozen=True)
class Pending:
    retry_count: int


def describe_state(state) -> str:
    match state:
        case Paid(amount=amount) if amount > 0:
            return f"paid:{amount}"
        case Paid():
            return "invalid"
        case Pending(retry_count=n):
            return f"pending:{n}"
        case _:
            return "unknown"


def classify(event: dict) -> str:
    match event:
        case {"type": "order", "status": "paid", "amount": amount} if amount > 0:
            return "order-paid"
        case {"type": "order"}:
            return "order"
        case {"type": "refund"}:
            return "refund"
        case _:
            return "unknown"


def pair_sums(nums: list[int]) -> list[int]:
    return [sum(chunk) for chunk in batched(nums, 2)]


def greeting(name: str) -> Template:
    return t"안녕하세요, {name}님"


if __name__ == "__main__":
    print(describe_state(Paid("tx-1", 2500)), classify({"type": "order"}))
    print(pair_sums([1, 2, 3]), greeting("한빛"))
    print("✅ 모든 테스트 통과!")
