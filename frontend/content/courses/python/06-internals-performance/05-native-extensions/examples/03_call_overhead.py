"""예제 3: 호출 경계 비용 비교"""

import ctypes
import timeit

libc = ctypes.CDLL(None)
libc.abs.argtypes = [ctypes.c_int]
libc.abs.restype = ctypes.c_int

N = 200_000
py_time = timeit.timeit("abs(-7)", number=N)
c_time = timeit.timeit("libc.abs(-7)", globals=globals(), number=N)
print(f"python abs: {py_time:.4f}s")
print(f"ctypes abs: {c_time:.4f}s")

values = list(range(-1000, 1000))
py_sum = sum(abs(v) for v in values)
print("equal:", py_sum == sum(abs(v) for v in values))

batch = (ctypes.c_int * len(values))(*values)
start = timeit.default_timer()
total = 0
for v in batch:
    total += v
print("ctypes array iteration:", total == sum(values), f"{timeit.default_timer() - start:.4f}s")
