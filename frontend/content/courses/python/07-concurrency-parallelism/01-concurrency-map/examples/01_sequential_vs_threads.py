"""예제 1: 같은 I/O 작업을 순차 실행과 스레드 풀로 비교합니다.

주문 조회 API가 0.05초 걸린다고 가정합니다. 순차 실행은 대기 시간이
그대로 쌓이지만, 스레드 풀은 대기를 겹칠 수 있습니다.
"""

import time
from concurrent.futures import ThreadPoolExecutor


def fetch_order(order_id: int) -> str:
    """외부 API 호출을 흉내 냅니다. (실제 네트워크는 사용하지 않습니다)"""
    time.sleep(0.05)
    return f"ORD-{order_id:03d}"


def run_sequential(order_ids: list[int]) -> list[str]:
    return [fetch_order(order_id) for order_id in order_ids]


def run_threaded(order_ids: list[int], workers: int = 6) -> list[str]:
    with ThreadPoolExecutor(max_workers=workers) as pool:
        # map 은 입력 순서를 그대로 유지합니다.
        return list(pool.map(fetch_order, order_ids))


if __name__ == "__main__":
    order_ids = list(range(1, 7))

    start = time.perf_counter()
    sequential = run_sequential(order_ids)
    sequential_time = time.perf_counter() - start

    start = time.perf_counter()
    threaded = run_threaded(order_ids)
    threaded_time = time.perf_counter() - start

    print("순차 결과:", sequential)
    print(f"순차 실행: {sequential_time:.2f}초")

    print("스레드 결과:", threaded)
    print(f"스레드 풀: {threaded_time:.2f}초")

    # 결과가 같다는 사실이 성능보다 먼저입니다.
    assert sequential == threaded
    print("두 방식의 결과가 동일합니다.")
