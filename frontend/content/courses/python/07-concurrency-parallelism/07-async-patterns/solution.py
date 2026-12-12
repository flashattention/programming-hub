"""정답: 토큰 버킷과 지수 백오프 재시도"""

from __future__ import annotations

import asyncio
import time


class TokenBucket:
    def __init__(self, rate: float, capacity: float, clock=time.monotonic) -> None:
        if rate <= 0 or capacity <= 0:
            raise ValueError("rate 와 capacity 는 양수여야 합니다")
        self.rate = rate
        self.capacity = capacity
        self._tokens = capacity
        self._clock = clock
        self._last = clock()

    def try_acquire(self, amount: float = 1.0) -> bool:
        if amount <= 0 or amount > self.capacity:
            raise ValueError("amount 는 0보다 크고 capacity 이하여야 합니다")
        now = self._clock()
        elapsed = max(0.0, now - self._last)
        self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
        self._last = now
        if self._tokens >= amount:
            self._tokens -= amount
            return True
        return False


async def retry(call, attempts: int = 3, base_delay: float = 0.1, sleep=asyncio.sleep):
    if attempts < 1:
        raise ValueError("attempts 는 1 이상이어야 합니다")
    if base_delay < 0:
        raise ValueError("base_delay 는 0 이상이어야 합니다")

    for attempt in range(attempts):
        try:
            return await call()
        except (ConnectionError, TimeoutError):
            if attempt == attempts - 1:
                raise
            await sleep(base_delay * (2 ** attempt))
    raise AssertionError("도달하지 않습니다")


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
