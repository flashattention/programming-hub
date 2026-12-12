"""과제: NumPy 배열 연산을 완성하세요.

구현할 함수
1) line_totals(quantities, unit_prices) -> np.ndarray
   - quantities: (n, m), unit_prices: (m,)
   - 브로드캐스팅으로 각 행의 금액을 계산하고 axis=1로 합산
   - dtype은 float64
2) apply_discount(amounts, rate) -> np.ndarray
   - amounts를 float64로 변환한 새 배열에 (1 - rate)를 곱해 반환
   - 입력 배열은 절대 수정하지 않음
3) standardize(matrix) -> np.ndarray
   - 각 열(axis=0)을 평균 0, 표준편차 1로 변환
   - 표준편차가 0인 열은 0으로 채움
   - 입력은 수정하지 않고 float64 결과 반환
4) top_k_indices(scores, k) -> np.ndarray
   - 점수가 높은 순서의 인덱스 k개
   - k <= 0이면 빈 int 배열, k가 길이보다 크면 전체
   - 동점은 원래 순서를 유지(stable)

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import numpy as np


def line_totals(quantities: np.ndarray, unit_prices: np.ndarray) -> np.ndarray:
    # TODO
    return np.array([], dtype=np.float64)


def apply_discount(amounts: np.ndarray, rate: float) -> np.ndarray:
    # TODO
    return np.asarray(amounts, dtype=np.float64)


def standardize(matrix: np.ndarray) -> np.ndarray:
    # TODO
    return np.asarray(matrix, dtype=np.float64)


def top_k_indices(scores: np.ndarray, k: int) -> np.ndarray:
    # TODO
    return np.array([], dtype=np.int64)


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
