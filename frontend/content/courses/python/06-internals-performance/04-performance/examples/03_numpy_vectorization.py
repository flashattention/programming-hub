"""예제 3: numpy 벡터화와 파이썬 루프"""

import timeit

import numpy as np

size = 1_000_000
arr = np.arange(size)
python_list = list(range(size))


def python_sum() -> int:
    total = 0
    for value in python_list:
        total += value
    return total


start = timeit.default_timer()
py_total = python_sum()
py_time = timeit.default_timer() - start

start = timeit.default_timer()
np_total = int(arr.sum())
np_time = timeit.default_timer() - start

print("same total:", py_total == np_total)
print(f"python loop: {py_time:.4f}s")
print(f"numpy sum:   {np_time:.4f}s")

print("vector squares:", (arr[:5] ** 2).tolist())
print("dtype:", arr.dtype, "bytes:", arr.nbytes)

small = np.arange(4)
print("small numpy sum:", int(small.sum()))
