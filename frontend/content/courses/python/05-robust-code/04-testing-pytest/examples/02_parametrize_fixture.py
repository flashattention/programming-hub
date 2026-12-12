"""예제 2: parametrize와 fixture — pytest로 직접 실행"""

import sys

import pytest


def calculate_fee(amount: int) -> int:
    if amount < 0:
        raise ValueError("금액은 0 이상이어야 합니다")
    if amount == 0:
        return 0
    if amount <= 10_000:
        return 100
    return amount // 100


@pytest.fixture
def order():
    return {"id": "HB-1", "amount": 10_000}


@pytest.mark.parametrize(
    ("amount", "expected"),
    [(0, 0), (1, 100), (10_000, 100), (10_001, 100), (20_000, 200)],
)
def test_fee_boundaries(amount, expected):
    assert calculate_fee(amount) == expected


def test_fee_negative():
    with pytest.raises(ValueError):
        calculate_fee(-1)


def test_fixture_order(order):
    assert order["id"].startswith("HB-")


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
