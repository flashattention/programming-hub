# hub: free-threaded
"""예제 3: free-threaded 빌드에서 GIL 상태와 스레드 병렬을 확인합니다.

이 파일은 `# hub: free-threaded` 지시어로 3.14t 에서 실행됩니다.
일반 GIL 빌드에서도 실행되지만, 그 경우 병렬 효과는 나타나지 않습니다.
"""

import sys
import threading
import time


def cpu_task(n: int) -> int:
    total = 0
    for i in range(n):
        total += i * i
    return total


def measure_sequential(limits: list[int]) -> list[int]:
    start = time.perf_counter()
    results = [cpu_task(n) for n in limits]
    print(f"순차 {len(limits)}건: {time.perf_counter() - start:.3f}초")
    return results


def measure_threads(limits: list[int]) -> list[int]:
    results: list[int] = [0] * len(limits)

    def run(index: int, n: int) -> None:
        results[index] = cpu_task(n)

    threads = [
        threading.Thread(target=run, args=(index, n))
        for index, n in enumerate(limits)
    ]
    start = time.perf_counter()
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    print(f"스레드 {len(limits)}건: {time.perf_counter() - start:.3f}초")
    return results


if __name__ == "__main__":
    print("버전:", sys.version.split()[0])
    print("free-threading 빌드:", "free-threading" in sys.version)
    print("GIL 사용:", sys._is_gil_enabled())

    if "free-threading" in sys.version:
        assert sys._is_gil_enabled() is False, "free-threaded 실행에서는 GIL 이 꺼져 있어야 합니다"

    limits = [200_000, 200_000, 200_000, 200_000]
    expected = [cpu_task(n) for n in limits]

    sequential = measure_sequential(limits)
    parallel = measure_threads(limits)

    assert sequential == expected
    assert parallel == expected
    print("계산 결과는 두 방식 모두 동일합니다.")
