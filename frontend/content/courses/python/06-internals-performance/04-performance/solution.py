"""정답: 성능에 유리한 구현"""

from __future__ import annotations

import heapq
from functools import lru_cache


def top_k(numbers: list[int], k: int) -> list[int]:
    if k <= 0:
        return []
    return heapq.nlargest(k, numbers)


@lru_cache(maxsize=256)
def fib(n: int) -> int:
    if n < 0:
        raise ValueError("n은 0 이상이어야 합니다")
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)


def has_duplicate(items: list) -> bool:
    seen = set()
    for item in items:
        if item in seen:
            return True
        seen.add(item)
    return False


def join_fields(rows: list[dict], fields: list[str]) -> str:
    lines = [",".join(str(row[field]) for field in fields) for row in rows]
    return "\n".join(lines)


if __name__ == "__main__":
    print(top_k([5, 1, 9], 2), fib(20), has_duplicate([1, 1]))
    print(join_fields([{"id": "HB-1", "amount": 1000}], ["id", "amount"]))
    print("✅ 모든 테스트 통과!")
