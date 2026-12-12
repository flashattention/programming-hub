"""예제 3: queue.Queue 기반 파이프라인과 안전한 종료

생산자가 주문을 넣고, 워커가 금액을 계산합니다.
종료는 센티널(None)로 알리고, 하트비트 스레드는 Event 로 정리합니다.
"""

import queue
import threading
import time

ORDERS = [("ORD-1", 2, 12_000), ("ORD-2", 1, 45_000), ("ORD-3", 3, 7_500)]
STOP = object()


def main() -> None:
    work: queue.Queue = queue.Queue(maxsize=4)
    results: queue.Queue = queue.Queue()
    stop_event = threading.Event()

    def worker(name: str) -> None:
        while True:
            order = work.get()
            try:
                if order is STOP:
                    return
                order_id, quantity, unit_price = order
                total = quantity * unit_price
                time.sleep(0.01)     # 계산 시간 흉내
                results.put((order_id, total))
            finally:
                work.task_done()

    def heartbeat() -> None:
        beats = 0
        while not stop_event.wait(0.02):
            beats += 1
        print(f"하트비트 종료 (총 {beats}회)")

    workers = [threading.Thread(target=worker, args=(f"w{i}",)) for i in range(2)]
    beat = threading.Thread(target=heartbeat, daemon=True)
    for t in workers:
        t.start()
    beat.start()

    for order in ORDERS:
        work.put(order)
    for _ in workers:
        work.put(STOP)

    work.join()
    for t in workers:
        t.join()

    stop_event.set()
    beat.join()

    collected = [results.get() for _ in range(len(ORDERS))]
    print("파이프라인 결과:", sorted(collected))
    assert sorted(collected) == [("ORD-1", 24_000), ("ORD-2", 45_000), ("ORD-3", 22_500)]
    assert all(not t.is_alive() for t in workers)


if __name__ == "__main__":
    main()
    print("모든 워커가 안전하게 종료되었습니다.")
