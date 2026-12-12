"""예제 1: Process와 Queue 로 결과를 주고받습니다."""

import multiprocessing as mp


def sum_range(start: int, end: int, out: mp.Queue) -> None:
    out.put((start, sum(range(start, end))))


if __name__ == "__main__":
    ctx = mp.get_context("spawn")
    out: mp.Queue = ctx.Queue()
    parts = [(0, 10_000), (10_000, 20_000), (20_000, 30_000)]

    procs = [ctx.Process(target=sum_range, args=(a, b, out)) for a, b in parts]
    for p in procs:
        p.start()

    collected = [out.get(timeout=10) for _ in procs]
    for p in procs:
        p.join(timeout=10)

    collected.sort()
    print("부분합:", collected)
    print("전체:", sum(value for _, value in collected))

    assert [start for start, _ in collected] == [a for a, _ in parts]
    assert sum(value for _, value in collected) == sum(range(30_000))
    print("시작 방식:", mp.get_start_method())
