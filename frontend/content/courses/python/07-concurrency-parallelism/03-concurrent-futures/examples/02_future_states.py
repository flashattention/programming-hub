"""예제 2: Future 의 상태, 예외, 취소, 타임아웃을 확인합니다."""

import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError


def gated_task(value: int, gate: threading.Event) -> int:
    gate.wait(2)
    return value * 10


def parse(raw: str) -> int:
    return int(raw)


if __name__ == "__main__":
    gate = threading.Event()

    with ThreadPoolExecutor(max_workers=1) as pool:
        running = pool.submit(gated_task, 1, gate)
        queued = pool.submit(gated_task, 2, gate)

        while not running.running():
            time.sleep(0.001)

        print("실행 중:", running.running())
        print("대기 작업 취소:", queued.cancel())     # 아직 시작 전이므로 True
        print("취소 확인:", queued.cancelled())

        try:
            running.result(timeout=0.05)
        except TimeoutError:
            print("타임아웃: 아직 끝나지 않았습니다.")

        gate.set()
        print("결과:", running.result())
        print("예외 없음:", running.exception() is None)

    with ThreadPoolExecutor(max_workers=1) as pool:
        bad = pool.submit(parse, "사십이")
        try:
            bad.result()
        except ValueError as exc:
            print("예외 전파:", exc)
        print("예외 보관:", type(bad.exception()).__name__)

    assert running.result() == 10
    assert queued.cancelled()
