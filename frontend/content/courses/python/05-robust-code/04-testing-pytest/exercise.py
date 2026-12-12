"""과제: 테스트 가능한 함수를 완성하세요.

1) parse_amount(raw: str) -> int
   - 앞뒤 공백 제거, 쉼표 제거
   - 빈 문자열·숫자가 아니면 ValueError
   - 음수면 ValueError

2) calculate_fee(amount: int) -> int
   - amount < 0 이면 ValueError
   - 0 이면 0
   - 1 ~ 10,000 이면 100
   - 10,000 초과면 amount // 100

3) chunked(items: Sequence[T], size: int) -> Iterator[list[T]]
   - size <= 0 이면 ValueError
   - size 개씩 나눈 리스트를 순서대로 yield

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence


def parse_amount(raw: str) -> int:
    # TODO
    raise NotImplementedError("parse_amount를 구현하세요")


def calculate_fee(amount: int) -> int:
    # TODO
    raise NotImplementedError("calculate_fee를 구현하세요")


def chunked[T](items: Sequence[T], size: int) -> Iterator[list[T]]:
    # TODO
    raise NotImplementedError("chunked를 구현하세요")


if __name__ == "__main__":
    try:
        assert parse_amount(" 1,000 ") == 1000
        assert parse_amount("0") == 0
        for bad in ("", "abc", "-1", "1.5", "1,2,3"):
            try:
                parse_amount(bad)
            except ValueError:
                pass
            else:
                raise AssertionError(f"{bad!r} 는 ValueError여야 합니다")

        cases = [(0, 0), (1, 100), (10_000, 100), (10_001, 100), (20_000, 200)]
        for amount, expected in cases:
            assert calculate_fee(amount) == expected, (amount, calculate_fee(amount))

        try:
            calculate_fee(-1)
        except ValueError:
            pass
        else:
            raise AssertionError("음수 수수료는 ValueError여야 합니다")

        assert list(chunked([1, 2, 3, 4, 5], 2)) == [[1, 2], [3, 4], [5]]
        assert list(chunked([], 3)) == []
        assert list(chunked([1], 10)) == [[1]]

        for size in (0, -1):
            try:
                list(chunked([1, 2], size))
            except ValueError:
                pass
            else:
                raise AssertionError("size <= 0 은 ValueError여야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
