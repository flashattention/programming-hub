"""예제 2: InterpreterPoolExecutor vs ThreadPoolExecutor

결과는 항상 같습니다. 시간은 출력만 하고 assert 하지 않습니다.
"""

import time
from concurrent.futures import InterpreterPoolExecutor, ThreadPoolExecutor


def cpu_task(n: int) -> int:
    total = 0
    for i in range(n):
        total += i * i
    return total


def measure(label: str, pool_cls, limits: list[int]) -> list[int]:
    start = time.perf_counter()
    with pool_cls(max_workers=2) as pool:
        results = list(pool.map(cpu_task, limits))
    print(f"{label}: {time.perf_counter() - start:.3f}초")
    return results


if __name__ == "__main__":
    limits = [150_000, 150_000]
    expected = [cpu_task(n) for n in limits]

    thread_results = measure("ThreadPool", ThreadPoolExecutor, limits)
    interp_results = measure("InterpreterPool", InterpreterPoolExecutor, limits)

    print("결과 일치:", thread_results == interp_results == expected)
    assert thread_results == expected
    assert interp_results == expected
    print("두 실행기 모두 같은 계산 결과를 냈습니다.")
