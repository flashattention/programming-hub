"""예제 3: 전문화 관찰과 지역 변수 비용"""

import dis
import timeit


def add(a, b):
    return a + b


for _ in range(50_000):
    add(1, 2)

print("--- adaptive=True (워밍업 후) ---")
dis.dis(add, adaptive=True, show_caches=True)

GLOBAL_VALUE = 10


def use_global(n: int) -> int:
    total = 0
    for _ in range(n):
        total += GLOBAL_VALUE
    return total


def use_local(n: int) -> int:
    total = 0
    value = GLOBAL_VALUE
    for _ in range(n):
        total += value
    return total


print("global:", use_global(1000))
print("local:", use_local(1000))
print("global time:", timeit.timeit("use_global(10_000)", globals=globals(), number=20))
print("local time:", timeit.timeit("use_local(10_000)", globals=globals(), number=20))
