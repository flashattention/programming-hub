"""예제 2: I/O 바운드와 CPU 바운드에서 스레드의 효과가 다릅니다.

시간은 출력만 하고 assert 하지 않습니다. 머신마다 값이 다르기 때문입니다.
대신 계산 결과가 정확한지 확인합니다.
"""

import time
from concurrent.futures import ThreadPoolExecutor


def io_task(seconds: float) -> str:
    time.sleep(seconds)
    return "done"


def cpu_task(n: int) -> int:
    total = 0
    for i in range(n):
        total += i * i
    return total


def measure(label: str, fn) -> None:
    start = time.perf_counter()
    result = fn()
    elapsed = time.perf_counter() - start
    print(f"{label}: {elapsed:.3f}초")


if __name__ == "__main__":
    n = 400_000

    # CPU 바운드: 스레드를 늘려도 순수 파이썬 연산은 직렬화됩니다.
    measure("CPU 순차 2건", lambda: [cpu_task(n), cpu_task(n)])
    with ThreadPoolExecutor(max_workers=2) as pool:
        measure("CPU 스레드 2건", lambda: list(pool.map(cpu_task, [n, n])))

    # I/O 바운드: 대기 시간이 겹쳐서 전체 시간이 줄어듭니다.
    measure("I/O 순차 4건", lambda: [io_task(0.05) for _ in range(4)])
    with ThreadPoolExecutor(max_workers=4) as pool:
        measure("I/O 스레드 4건", lambda: list(pool.map(io_task, [0.05] * 4)))

    expected = sum(i * i for i in range(n))
    assert cpu_task(n) == expected
    assert all(io_task(0) == "done" for _ in range(2))

    print()
    print("해석 포인트")
    print("- CPU 작업: 스레드 수를 늘려도 시간이 거의 줄지 않습니다.")
    print("- I/O 작업: 대기 시간이 겹쳐져 전체 시간이 크게 줄어듭니다.")
