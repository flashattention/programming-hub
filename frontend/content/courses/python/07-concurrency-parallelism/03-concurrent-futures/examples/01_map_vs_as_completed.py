"""예제 1: map 은 입력 순서, as_completed 는 완료 순서로 결과를 줍니다."""

import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def fetch_order(order_id: int) -> str:
    time.sleep(0.01 * (order_id % 3))
    return f"order-{order_id}"


if __name__ == "__main__":
    order_ids = [3, 1, 2, 5, 4]

    with ThreadPoolExecutor(max_workers=3) as pool:
        ordered = list(pool.map(fetch_order, order_ids))
        print("map (입력 순서):", ordered)

        futures = {pool.submit(fetch_order, oid): oid for oid in order_ids}
        completed = []
        for future in as_completed(futures):
            completed.append(future.result())
            print("완료:", completed[-1])

    print("as_completed (완료 순서):", completed)

    # 두 방식 모두 같은 작업 집합을 처리합니다.
    assert sorted(ordered) == sorted(completed)
    assert ordered == [f"order-{oid}" for oid in order_ids]
    print("두 방식의 결과 집합이 같고, map 은 입력 순서를 유지합니다.")
