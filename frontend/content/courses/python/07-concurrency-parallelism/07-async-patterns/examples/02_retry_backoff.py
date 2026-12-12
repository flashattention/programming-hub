"""예제 2: 지수 백오프 재시도를 가짜 sleep 으로 결정적으로 검증합니다."""

import asyncio


class FlakyAPI:
    def __init__(self, fail_times: int) -> None:
        self.fail_times = fail_times
        self.calls = 0

    async def call(self) -> str:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise ConnectionError(f"일시 오류 {self.calls}")
        return "ok"


async def retry(call, attempts: int = 4, base: float = 0.1, sleep=asyncio.sleep) -> str:
    delays: list[float] = []
    for attempt in range(attempts):
        try:
            return await call()
        except (ConnectionError, TimeoutError):
            if attempt == attempts - 1:
                raise
            delay = base * (2 ** attempt)
            delays.append(delay)
            await sleep(delay)
    raise AssertionError("도달하지 않습니다")


async def main() -> None:
    delays: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        delays.append(seconds)

    api = FlakyAPI(fail_times=3)
    result = await retry(api.call, attempts=4, base=0.1, sleep=fake_sleep)

    print("결과:", result)
    print("호출 횟수:", api.calls)
    print("재시도 간격:", delays)
    assert result == "ok"
    assert api.calls == 4
    assert delays == [0.1, 0.2, 0.4]

    always = FlakyAPI(fail_times=10)
    try:
        await retry(always.call, attempts=3, base=0.1, sleep=fake_sleep)
    except ConnectionError as exc:
        print("마지막 오류 전파:", exc)
    assert always.calls == 3


if __name__ == "__main__":
    asyncio.run(main())
    print("백오프 간격이 2배씩 증가했습니다.")
