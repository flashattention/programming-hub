"""과제: 성능에 유리한 구현을 완성하세요.

1) top_k(numbers, k) -> list[int]
   - heapq.nlargest로 큰 값 k개를 내림차순 반환
   - k <= 0 이면 빈 리스트, k가 길이보다 크면 전체
2) fib(n) -> int
   - functools.lru_cache(maxsize=256) 사용
   - n < 0 이면 ValueError
3) has_duplicate(items) -> bool
   - set으로 O(n)에 중복 판별
4) join_fields(rows, fields) -> str
   - 각 row의 fields 값을 쉼표로 연결, 행은 개행으로 연결
   - 마지막 개행 없음

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import heapq
from functools import lru_cache


def top_k(numbers: list[int], k: int) -> list[int]:
    # TODO
    return []


@lru_cache(maxsize=256)
def fib(n: int) -> int:
    # TODO
    raise NotImplementedError("fib를 구현하세요")


def has_duplicate(items: list) -> bool:
    # TODO
    return False


def join_fields(rows: list[dict], fields: list[str]) -> str:
    # TODO
    return ""


if __name__ == "__main__":
    try:
        assert top_k([5, 1, 9, 3, 7], 3) == [9, 7, 5]
        assert top_k([1, 2], 0) == []
        assert top_k([1, 2], 10) == [2, 1]
        assert top_k([], 3) == []

        assert fib(0) == 0
        assert fib(1) == 1
        assert fib(10) == 55
        assert fib(100) == 354224848179261915075
        info = fib.cache_info()
        assert info.hits > 0, "캐시가 사용되어야 합니다"
        fib.cache_clear()

        try:
            fib(-1)
        except ValueError:
            pass
        else:
            raise AssertionError("음수는 ValueError여야 합니다")

        assert has_duplicate([1, 2, 3, 2]) is True
        assert has_duplicate([1, 2, 3]) is False
        assert has_duplicate([]) is False

        rows = [
            {"id": "HB-1", "amount": 1000},
            {"id": "HB-2", "amount": 2500},
        ]
        assert join_fields(rows, ["id", "amount"]) == "HB-1,1000\nHB-2,2500"
        assert join_fields([], ["id"]) == ""

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
