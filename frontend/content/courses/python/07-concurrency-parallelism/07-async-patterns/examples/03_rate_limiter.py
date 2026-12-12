"""예제 3: 토큰 버킷 레이트 리밋을 가짜 시계로 검증합니다."""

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


if __name__ == "__main__":
    now = [0.0]
    bucket = TokenBucket(rate=2, capacity=4, clock=lambda: now[0])

    decisions = []
    decisions.append(bucket.try_acquire(4))     # True, 버킷 소진
    decisions.append(bucket.try_acquire(1))     # False

    now[0] = 0.5                                 # 1토큰 충전
    decisions.append(bucket.try_acquire(1))     # True

    now[0] = 1.0                                 # 1토큰 더
    decisions.append(bucket.try_acquire(1))     # True
    decisions.append(bucket.try_acquire(1))     # False

    now[0] = 10.0                                # 오래 기다려도 capacity 까지만
    decisions.append(bucket.try_acquire(4))     # True
    decisions.append(bucket.try_acquire(1))     # False

    print("결정:", decisions)
    assert decisions == [True, False, True, True, False, True, False]
    print("토큰 버킷이 시간에 따라 정확히 충전되었습니다.")
