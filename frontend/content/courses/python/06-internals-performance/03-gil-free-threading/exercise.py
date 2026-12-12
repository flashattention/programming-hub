"""과제: 스레드 안전한 카운터와 병렬 합계를 구현하세요.

1) SafeCounter
   - __init__: 값 0, Lock 생성
   - increment(n=1): 락으로 보호해 값을 증가
   - value 프로퍼티: 현재 값
2) parallel_sum(numbers, workers=4) -> int
   - 리스트를 workers 개 청크로 나눠 ThreadPoolExecutor로 합산
   - 결과 합을 반환 (빈 리스트는 0)
3) run_threads(target, count)
   - count 개 스레드를 만들어 target을 실행하고 모두 join
   - 스레드 리스트를 반환

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor


class SafeCounter:
    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self, n: int = 1) -> None:
        # TODO
        pass

    @property
    def value(self) -> int:
        # TODO
        return self._value


def parallel_sum(numbers: list[int], workers: int = 4) -> int:
    # TODO
    return 0


def run_threads(target, count: int) -> list[threading.Thread]:
    # TODO
    return []


if __name__ == "__main__":
    try:
        counter = SafeCounter()

        def work() -> None:
            for _ in range(1000):
                counter.increment()

        threads = run_threads(work, 8)
        assert len(threads) == 8
        assert all(not t.is_alive() for t in threads)
        assert counter.value == 8000, counter.value

        counter.increment(5)
        assert counter.value == 8005

        assert parallel_sum(list(range(10_000))) == sum(range(10_000))
        assert parallel_sum([]) == 0
        assert parallel_sum([7]) == 7
        assert parallel_sum([1, 2, 3, 4, 5], workers=2) == 15

        try:
            parallel_sum([1, 2], workers=0)
        except ValueError:
            pass
        else:
            raise AssertionError("workers <= 0 은 ValueError여야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
