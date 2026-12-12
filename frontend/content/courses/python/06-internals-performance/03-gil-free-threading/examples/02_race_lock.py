"""예제 2: 데이터 레이스와 락"""

import threading


def run_unsafe(workers: int = 4, loops: int = 50_000) -> int:
    counter = 0

    def increment() -> None:
        nonlocal counter
        for _ in range(loops):
            counter += 1

    threads = [threading.Thread(target=increment) for _ in range(workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return counter


def run_safe(workers: int = 4, loops: int = 50_000) -> int:
    counter = 0
    lock = threading.Lock()

    def increment() -> None:
        nonlocal counter
        for _ in range(loops):
            with lock:
                counter += 1

    threads = [threading.Thread(target=increment) for _ in range(workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return counter


expected = 4 * 50_000
print("unsafe:", run_unsafe(), "expected:", expected)
print("safe:", run_safe(), "expected:", expected)
