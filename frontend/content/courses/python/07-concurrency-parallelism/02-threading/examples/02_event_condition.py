"""예제 2: Event 로 준비 신호를 기다리고, Condition 으로 소비합니다."""

import threading
from collections import deque


def event_demo() -> None:
    ready = threading.Event()
    config: dict[str, str] = {}
    started: list[str] = []

    def worker(name: str) -> None:
        ready.wait()                 # 설정이 준비될 때까지 대기
        started.append(f"{name}:{config['db']}")

    workers = [threading.Thread(target=worker, args=(f"w{i}",)) for i in range(3)]
    for t in workers:
        t.start()

    config["db"] = "orders"
    ready.set()                      # 대기 중인 모든 스레드를 깨웁니다.

    for t in workers:
        t.join()

    print("Event 결과:", sorted(started))
    assert len(started) == 3
    assert all(item.endswith("orders") for item in started)


def condition_demo() -> None:
    cond = threading.Condition()
    items: deque[int] = deque()
    consumed: list[int] = []

    def produce() -> None:
        for value in (10, 20, 30):
            with cond:
                items.append(value)
                cond.notify()        # 소비자 하나를 깨웁니다.

    def consume() -> None:
        while True:
            with cond:
                while not items:
                    cond.wait()
                value = items.popleft()
            if value is None:
                return
            consumed.append(value)

    consumer = threading.Thread(target=consume)
    consumer.start()
    producer = threading.Thread(target=produce)
    producer.start()
    producer.join()

    with cond:
        items.append(None)
        cond.notify()
    consumer.join()

    print("Condition 결과:", sorted(consumed))
    assert sorted(consumed) == [10, 20, 30]


if __name__ == "__main__":
    event_demo()
    condition_demo()
    print("Event 와 Condition 이 정상 동작했습니다.")
