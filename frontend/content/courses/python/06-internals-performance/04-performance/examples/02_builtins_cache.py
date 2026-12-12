"""예제 2: 내장 함수·문자열·캐시"""

import timeit
from functools import lru_cache

numbers = list(range(200_000))

loop_total = 0
for n in numbers:
    loop_total += n
print("loop == sum:", loop_total == sum(numbers))

print("sum:", timeit.timeit("sum(numbers)", globals=globals(), number=200))
print(
    "loop:",
    timeit.timeit(
        "total = 0\nfor n in numbers:\n    total += n",
        globals=globals(),
        number=200,
    ),
)

parts = [str(i) for i in range(5_000)]
print("join == concat:", "".join(parts) == "".join(parts))


@lru_cache(maxsize=256)
def fib(n: int) -> int:
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)


print("fib(100):", fib(100))
print("cache:", fib.cache_info())
fib.cache_clear()
print("after clear:", fib.cache_info())
