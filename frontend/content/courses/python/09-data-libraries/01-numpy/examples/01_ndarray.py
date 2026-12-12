"""예제 1: ndarray의 shape·dtype·strides와 생성 방법을 확인합니다."""

from __future__ import annotations

import numpy as np

orders = np.array([[1000, 2000, 1500], [1200, 1800, 900]], dtype=np.int32)
print("orders:")
print(orders)
print("shape:", orders.shape, "ndim:", orders.ndim, "dtype:", orders.dtype)
print("itemsize:", orders.itemsize, "nbytes:", orders.nbytes)
print("strides:", orders.strides)

transposed = orders.T
print("\ntranspose shape:", transposed.shape, "strides:", transposed.strides)
print("전치는 데이터를 복사하지 않고 strides만 바꿉니다.")

print("\n생성 함수:")
print("arange:", np.arange(6))
print("linspace:", np.linspace(0, 1, 5))
print("zeros:", np.zeros((2, 3), dtype=np.float32).tolist())
print("full:", np.full((2, 2), 7).tolist())
print("eye:\n", np.eye(3))

reshaped = np.arange(12).reshape(3, 4)
print("\nreshape:", reshaped.shape)
print(reshaped)

print("\nastype은 새 배열:")
as_float = reshaped.astype(np.float64)
as_float[0, 0] = 99.5
print("원본 첫 값:", reshaped[0, 0], "복사본 첫 값:", as_float[0, 0])
print("result_type(int8, float32):", np.result_type(np.int8, np.float32))
