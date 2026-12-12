"""예제 2: 브로드캐스팅·마스킹·axis 집계로 매출을 계산합니다."""

from __future__ import annotations

import numpy as np

# 행: 요일(월·화), 열: 지역(서울·부산·대구)
sales = np.array([[100, 200, 300], [150, 250, 350]], dtype=np.float64)
region_weight = np.array([1.0, 0.5, 2.0])
print("sales shape:", sales.shape)

weighted = sales * region_weight
print("\n지역 가중치 적용:")
print(weighted)
print("결과 shape:", weighted.shape)

col_factor = np.array([[1.0], [1.5]])
print("\n행별 배수 적용:")
print(sales * col_factor)

print("\naxis 집계:")
print("axis=0 (지역별 합):", sales.sum(axis=0))
print("axis=1 (요일별 합):", sales.sum(axis=1))
print("keepdims shape:", sales.mean(axis=0, keepdims=True).shape)

mean = sales.mean(axis=0, keepdims=True)
std = sales.std(axis=0, keepdims=True)
z = (sales - mean) / np.where(std == 0, 1, std)
print("\n지역별 z-score:")
print(z)
print("열 평균:", z.mean(axis=0).round(6))

mask = sales >= 250
print("\n250 이상 마스크:")
print(mask)
print("선택된 값:", sales[mask])
print("선택 합계:", sales[mask].sum())

print("\nnp.where 예:")
print(np.where(sales >= 250, "high", "low"))
