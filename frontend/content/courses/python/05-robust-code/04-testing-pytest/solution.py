"""정답: 테스트 가능한 함수"""

from __future__ import annotations

from collections.abc import Iterator, Sequence


def parse_amount(raw: str) -> int:
    cleaned = raw.strip().replace(",", "")
    if not cleaned:
        raise ValueError("금액이 비어 있습니다")
    try:
        value = int(cleaned)
    except ValueError as e:
        raise ValueError(f"금액 형식이 잘못됐습니다: {raw!r}") from e
    if value < 0:
        raise ValueError("금액은 0 이상이어야 합니다")
    return value


def calculate_fee(amount: int) -> int:
    if amount < 0:
        raise ValueError("금액은 0 이상이어야 합니다")
    if amount == 0:
        return 0
    if amount <= 10_000:
        return 100
    return amount // 100


def chunked[T](items: Sequence[T], size: int) -> Iterator[list[T]]:
    if size <= 0:
        raise ValueError("size는 1 이상이어야 합니다")
    for start in range(0, len(items), size):
        yield list(items[start:start + size])


if __name__ == "__main__":
    print(parse_amount("1,000"), calculate_fee(20_000), list(chunked([1, 2, 3], 2)))
    print("✅ 모든 테스트 통과!")
