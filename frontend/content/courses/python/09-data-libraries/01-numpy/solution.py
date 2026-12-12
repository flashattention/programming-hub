"""정답: NumPy 배열 연산."""

from __future__ import annotations

import numpy as np


def line_totals(quantities: np.ndarray, unit_prices: np.ndarray) -> np.ndarray:
    q = np.asarray(quantities, dtype=np.float64)
    p = np.asarray(unit_prices, dtype=np.float64)
    return (q * p).sum(axis=1)


def apply_discount(amounts: np.ndarray, rate: float) -> np.ndarray:
    result = np.array(amounts, dtype=np.float64, copy=True)
    result *= 1 - rate
    return result


def standardize(matrix: np.ndarray) -> np.ndarray:
    data = np.array(matrix, dtype=np.float64, copy=True)
    mean = data.mean(axis=0, keepdims=True)
    std = data.std(axis=0, keepdims=True)
    safe = np.where(std == 0, 1.0, std)
    result = (data - mean) / safe
    result[:, (std == 0).ravel()] = 0.0
    return result


def top_k_indices(scores: np.ndarray, k: int) -> np.ndarray:
    values = np.asarray(scores)
    if k <= 0:
        return np.array([], dtype=np.int64)
    order = np.argsort(-values, kind="stable")
    return order[:k].astype(np.int64)


# ---- 자가 채점 (exercise.py와 solution.py가 동일해야 합니다)
if __name__ == "__main__":
    try:
        quantities = np.array([[2, 1, 3], [1, 4, 1]], dtype=np.int64)
        prices = np.array([1000, 2500, 800], dtype=np.int64)
        totals = line_totals(quantities, prices)
        assert np.array_equal(totals, np.array([6900.0, 11800.0])), "수량×단가를 행별로 합산해야 합니다"
        assert totals.dtype == np.float64, "결과 dtype은 float64여야 합니다"

        amounts = np.array([1000, 2000], dtype=np.int64)
        discounted = apply_discount(amounts, 0.1)
        assert np.allclose(discounted, [900.0, 1800.0]), "10% 할인 결과를 확인하세요"
        assert np.array_equal(amounts, [1000, 2000]), "입력 배열을 수정하면 안 됩니다"
        assert discounted.dtype == np.float64, "할인 결과는 float64여야 합니다"

        matrix = np.array([[1.0, 5.0, 7.0], [2.0, 5.0, 8.0], [3.0, 5.0, 9.0]])
        before = matrix.copy()
        z = standardize(matrix)
        assert np.array_equal(matrix, before), "standardize는 입력을 수정하면 안 됩니다"
        assert np.allclose(z.mean(axis=0), [0.0, 0.0, 0.0], atol=1e-12), "열 평균이 0이어야 합니다"
        assert np.allclose(z.std(axis=0), [1.0, 0.0, 1.0], atol=1e-12), "상수 열은 0이어야 합니다"

        scores = np.array([0.8, 0.95, 0.7, 0.9])
        assert np.array_equal(top_k_indices(scores, 2), [1, 3]), "상위 점수의 인덱스를 반환해야 합니다"
        assert top_k_indices(scores, 0).size == 0, "k=0이면 빈 배열입니다"
        assert np.array_equal(top_k_indices(scores, 10), [1, 3, 0, 2]), "k가 길이보다 크면 전체를 반환합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
