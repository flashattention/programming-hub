"""예제 3: 블로킹 호출이 루프를 멈추는 모습과 to_thread 해법

출력 순서를 관찰하세요. 시간 값은 머신마다 다르므로 assert 하지 않습니다.
"""

import asyncio
import time


async def blocking_io() -> str:
    time.sleep(0.2)              # 이벤트 루프를 멈춥니다.
    return "blocking"


async def async_io() -> str:
    await asyncio.sleep(0.2)     # 루프가 다른 작업을 실행할 수 있습니다.
    return "async"


async def ticker(label: str) -> None:
    for i in range(3):
        await asyncio.sleep(0.05)
        print(f"{label} tick {i}")


def legacy_fetch(url: str) -> str:
    time.sleep(0.05)
    return f"ok:{url}"


async def main() -> None:
    print("--- 블로킹 호출과 ticker ---")
    await asyncio.gather(blocking_io(), ticker("A"))

    print("--- 비동기 호출과 ticker ---")
    await asyncio.gather(async_io(), ticker("B"))

    print("--- to_thread 로 블로킹 함수 격리 ---")
    results = await asyncio.gather(
        *(asyncio.to_thread(legacy_fetch, f"/{i}") for i in range(3))
    )
    print(results)

    assert results == ["ok:/0", "ok:/1", "ok:/2"]


if __name__ == "__main__":
    asyncio.run(main())
    print("블로킹 호출은 to_thread 로 분리할 수 있습니다.")
