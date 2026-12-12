"""과제: 최신 문법으로 상태·이벤트를 다루세요.

1) Paid(transaction_id, amount), Pending(retry_count) frozen dataclass
2) describe_state(state) -> str
   - Paid이고 amount > 0: "paid:{amount}"
   - Paid이고 amount <= 0: "invalid"
   - Pending: "pending:{retry_count}"
   - 그 외: "unknown"
   (match 문 사용)
3) classify(event: dict) -> str
   - {"type": "order", "status": "paid", "amount": amount} and amount > 0 → "order-paid"
   - {"type": "order"} → "order"
   - {"type": "refund"} → "refund"
   - 그 외 → "unknown"
4) pair_sums(nums: list[int]) -> list[int]
   - itertools.batched(nums, 2)로 2개씩 묶어 각 청크의 합을 반환
5) greeting(name: str) -> Template
   - t-string으로 Template 반환

실행: python exercise.py
정답: solution.py
"""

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
    # TODO: match 문
    raise NotImplementedError("describe_state를 구현하세요")


def classify(event: dict) -> str:
    # TODO: match 문
    raise NotImplementedError("classify를 구현하세요")


def pair_sums(nums: list[int]) -> list[int]:
    # TODO
    return []


def greeting(name: str) -> Template:
    # TODO
    raise NotImplementedError("greeting을 구현하세요")


if __name__ == "__main__":
    try:
        assert describe_state(Paid("tx-1", 2500)) == "paid:2500"
        assert describe_state(Paid("tx-2", 0)) == "invalid"
        assert describe_state(Pending(3)) == "pending:3"
        assert describe_state("other") == "unknown"

        assert classify({"type": "order", "status": "paid", "amount": 1000}) == "order-paid"
        assert classify({"type": "order", "status": "pending"}) == "order"
        assert classify({"type": "refund"}) == "refund"
        assert classify({"type": "x"}) == "unknown"

        assert pair_sums([1, 2, 3, 4, 5]) == [3, 7, 5]
        assert pair_sums([]) == []
        assert pair_sums([10]) == [10]

        template = greeting("한빛")
        assert isinstance(template, Template)
        assert template.values == ("한빛",), template.values
        assert "한빛" in str(template)

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
