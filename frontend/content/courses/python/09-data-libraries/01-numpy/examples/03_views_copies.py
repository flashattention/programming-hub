"""예제 3: 뷰와 복사의 차이, 정수 오버플로, float32 정밀도를 확인합니다."""

from __future__ import annotations

import numpy as np

base = np.arange(6).reshape(2, 3)
view = base[:, 1:]
print("base:")
print(base)
print("view shares memory:", np.shares_memory(base, view))

view[0, 0] = 99
print("\n뷰를 수정한 뒤 base:")
print(base)

fancy = base[[0, 1]]
fancy[0, 0] = -1
print("\n팬시 인덱싱 복사본 수정 뒤 base:")
print(base)
print("fancy shares memory:", np.shares_memory(base, fancy))

copy = base.astype(base.dtype, copy=True)
copy[0, 0] = 555
print("\n명시적 복사본 수정 뒤 base 첫 값:", base[0, 0])

small = np.array([120, 127], dtype=np.int8)
print("\nint8 오버플로:")
print("small:", small, "small + 1:", small + 1)
print("dtype:", (small + 1).dtype)

print("\nfloat32와 float64:")
a = np.float32(0.1)
b = np.float64(0.1)
print("a == b:", a == b)
print("isclose:", np.isclose(a, b))
print("float32 누적:", np.array([1, 2], dtype=np.float32).sum())
print("0.1을 세 번 더한 값(64bit):", np.repeat(np.float64(0.1), 3).sum())
