"""예제 3: cProfile·timeit·tracemalloc으로 측정"""

import cProfile
import pstats
import timeit
import tracemalloc


def build_list(n: int) -> list[int]:
    return [i * i for i in range(n)]


def build_gen(n: int) -> int:
    return sum(i * i for i in range(n))


profiler = cProfile.Profile()
profiler.enable()
build_list(200_000)
build_gen(200_000)
profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats("cumulative").print_stats(5)

list_time = timeit.timeit(lambda: build_list(1000), number=500)
gen_time = timeit.timeit(lambda: build_gen(1000), number=500)
print(f"list={list_time:.4f}s gen={gen_time:.4f}s")

tracemalloc.start()
data = [str(i) for i in range(50_000)]
snapshot = tracemalloc.take_snapshot()
tracemalloc.stop()
for stat in snapshot.statistics("lineno")[:3]:
    print(stat)
