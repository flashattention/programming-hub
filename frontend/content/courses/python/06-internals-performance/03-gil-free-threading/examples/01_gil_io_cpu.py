"""예제 1: GIL 확인과 CPU·I/O 작업 비교"""

import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor


def cpu_work(n: int) -> int:
    total = 0
    for i in range(n):
        total += i * i
    return total


def run_cpu_threads(n: int, workers: int) -> float:
    start = time.perf_counter()
    threads = [threading.Thread(target=cpu_work, args=(n,)) for _ in range(workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return time.perf_counter() - start


def io_task(seconds: float) -> float:
    time.sleep(seconds)
    return seconds


print("python:", sys.version.split()[0])
print("switch interval:", sys.getswitchinterval())
if hasattr(sys, "_is_gil_enabled"):
    print("GIL enabled:", sys._is_gil_enabled())
else:
    print("GIL 상태 API 없음")

start = time.perf_counter()
cpu_work(1_000_000)
print(f"single cpu: {time.perf_counter() - start:.3f}s")
print(f"2 threads cpu: {run_cpu_threads(1_000_000, 2):.3f}s")

start = time.perf_counter()
io_task(0.2)
print(f"single io: {time.perf_counter() - start:.3f}s")

start = time.perf_counter()
with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(io_task, [0.2] * 4))
print(f"4 threads io: {time.perf_counter() - start:.3f}s")
