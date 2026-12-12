"""예제 1: 경쟁 조건과 Lock

락이 없는 카운터는 실행할 때마다 결과가 달라질 수 있습니다.
락이 있는 카운터는 항상 정확합니다.
"""

import threading

ROUNDS = 30_000
THREADS = 4


def unsafe_run() -> int:
    counter = 0

    def work() -> None:
        nonlocal counter
        for _ in range(ROUNDS):
            counter += 1

    threads = [threading.Thread(target=work) for _ in range(THREADS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return counter


def safe_run() -> int:
    counter = 0
    lock = threading.Lock()

    def work() -> None:
        nonlocal counter
        for _ in range(ROUNDS):
            with lock:
                counter += 1

    threads = [threading.Thread(target=work) for _ in range(THREADS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return counter


if __name__ == "__main__":
    expected = ROUNDS * THREADS

    unsafe = unsafe_run()
    print(f"락 없음: {unsafe} (기대 {expected})")
    print("  -> 유실이 발생할 수 있습니다. 값은 실행마다 달라집니다.")

    safe = safe_run()
    print(f"락 있음: {safe} (기대 {expected})")

    assert safe == expected, "Lock 으로 감싼 카운터는 정확해야 합니다"
    print("Lock 으로 보호한 결과는 항상 정확합니다.")
