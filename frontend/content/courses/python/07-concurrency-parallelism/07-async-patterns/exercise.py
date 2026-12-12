"""과제: 토큰 버킷 레이트 리밋과 지수 백오프 재시도.

구현할 것
1) TokenBucket(rate, capacity, clock=time.monotonic)
   - rate, capacity 는 양수여야 하며 아니면 ValueError
   - 시작 토큰은 capacity
   - try_acquire(amount=1.0) -> bool
     * clock() 으로 경과 시간을 구해 elapsed * rate 만큼 충전 (capacity 상한)
     * 토큰이 충분하면 차감하고 True, 아니면 False
     * amount <= 0 또는 amount > capacity 이면 ValueError
2) async retry(call, attempts=3, base_delay=0.1, sleep=asyncio.sleep)
   - call() 을 실행하고, ConnectionError/TimeoutError 만 재시도합니다.
   - 재시도 간격은 base_delay * 2**attempt (0.1, 0.2, 0.4 ...)
   - sleep 은 주입 가능해야 합니다 (테스트에서 가짜 sleep 사용).
   - 마지막 시도에서도 실패하면 예외를 그대로 전파합니다.
   - attempts < 1 또는 base_delay < 0 이면 ValueError
   - ValueError 같은 영구 오류는 재시도하지 않고 즉시 전파합니다.

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import asyncio
import time


class TokenBucket:
    def __init__(self, rate: float, capacity: float, clock=time.monotonic) -> None:
        self.rate = rate
        self.capacity = capacity
        self._tokens = capacity
        self._clock = clock
        self._last = clock()

    def try_acquire(self, amount: float = 1.0) -> bool:
        # TODO
        return False


async def retry(call, attempts: int = 3, base_delay: float = 0.1, sleep=asyncio.sleep):
    # TODO
    return await call()


# ---- 자가 채점 ----------------------------------------------------------
async def main() -> None:
    now = [0.0]
    bucket = TokenBucket(rate=2, capacity=4, clock=lambda: now[0])
    decisions = [bucket.try_acquire(4), bucket.try_acquire(1)]

    now[0] = 0.5
    decisions.append(bucket.try_acquire(1))
    now[0] = 1.0
    decisions.append(bucket.try_acquire(1))
    decisions.append(bucket.try_acquire(1))
    now[0] = 10.0
    decisions.append(bucket.try_acquire(4))
    decisions.append(bucket.try_acquire(1))

    assert decisions == [True, False, True, True, False, True, False], decisions

    try:
        TokenBucket(rate=0, capacity=1)
    except ValueError:
        pass
    else:
        raise AssertionError("rate <= 0 은 ValueError 여야 합니다")

    try:
        bucket.try_acquire(0)
    except ValueError:
        pass
    else:
        raise AssertionError("amount <= 0 은 ValueError 여야 합니다")

    try:
        bucket.try_acquire(99)
    except ValueError:
        pass
    else:
        raise AssertionError("amount > capacity 는 ValueError 여야 합니다")

    delays: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        delays.append(seconds)

    calls = 0

    async def flaky() -> str:
        nonlocal calls
        calls += 1
        if calls < 3:
            raise ConnectionError(f"일시 오류 {calls}")
        return "ok"

    result = await retry(flaky, attempts=3, base_delay=0.1, sleep=fake_sleep)
    assert result == "ok"
    assert calls == 3
    assert delays == [0.1, 0.2], f"백오프 간격이 틀렸습니다: {delays}"

    always_calls = 0

    async def always_fail() -> str:
        nonlocal always_calls
        always_calls += 1
        raise TimeoutError("계속 실패")

    try:
        await retry(always_fail, attempts=2, base_delay=0.05, sleep=fake_sleep)
    except TimeoutError:
        pass
    else:
        raise AssertionError("마지막 시도의 예외가 전파되어야 합니다")
    assert always_calls == 2

    value_calls = 0

    async def permanent() -> str:
        nonlocal value_calls
        value_calls += 1
        raise ValueError("영구 오류")

    try:
        await retry(permanent, attempts=3, sleep=fake_sleep)
    except ValueError:
        pass
    else:
        raise AssertionError("ValueError 는 그대로 전파되어야 합니다")
    assert value_calls == 1, "영구 오류는 재시도하지 않아야 합니다"

    try:
        await retry(flaky, attempts=0)
    except ValueError:
        pass
    else:
        raise AssertionError("attempts < 1 은 ValueError 여야 합니다")


if __name__ == "__main__":
    try:
        asyncio.run(main())
        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
