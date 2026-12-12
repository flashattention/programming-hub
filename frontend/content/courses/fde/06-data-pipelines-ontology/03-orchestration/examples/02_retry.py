"""예제 2: 일시 오류 재시도와 데이터 오류 구분"""

import time


class TransientError(Exception):
    pass


class DataError(Exception):
    pass


calls = {"n": 0}


def flaky_task():
    calls["n"] += 1
    print("attempt", calls["n"])
    if calls["n"] < 3:
        raise TransientError("temporary")
    print("success")


def retry(task, max_attempts: int = 3, base_delay: float = 0.0):
    for attempt in range(max_attempts):
        try:
            task()
            return "success"
        except TransientError:
            if attempt == max_attempts - 1:
                return "failed"
            time.sleep(min(base_delay * (2**attempt), 1.0))
        except DataError as e:
            print("데이터 오류, 재시도하지 않음:", e)
            return "quarantined"
    return "failed"


print("result:", retry(flaky_task, max_attempts=3))
