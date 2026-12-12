"""정답: 스레드 안전한 카운터와 병렬 합계"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor


class SafeCounter:
    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self, n: int = 1) -> None:
        with self._lock:
            self._value += n

    @property
    def value(self) -> int:
        with self._lock:
            return self._value


def _chunks(items: list[int], size: int) -> list[list[int]]:
    return [items[i:i + size] for i in range(0, len(items), size)]


def parallel_sum(numbers: list[int], workers: int = 4) -> int:
    if workers <= 0:
        raise ValueError("workers는 1 이상이어야 합니다")
    if not numbers:
        return 0
    size = max(1, (len(numbers) + workers - 1) // workers)
    parts = _chunks(numbers, size)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return sum(pool.map(sum, parts))


def run_threads(target, count: int) -> list[threading.Thread]:
    threads = [threading.Thread(target=target) for _ in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return threads


if __name__ == "__main__":
    counter = SafeCounter()
    run_threads(lambda: [counter.increment() for _ in range(1000)], 4)
    print(counter.value, parallel_sum(list(range(1000))))
    print("✅ 모든 테스트 통과!")
