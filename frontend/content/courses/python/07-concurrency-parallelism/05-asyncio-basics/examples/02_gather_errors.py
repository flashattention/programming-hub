"""예제 2: gather 의 예외 처리와 결과 순서"""

import asyncio


async def parse(raw: str) -> int:
    await asyncio.sleep(0)
    return int(raw)


async def main() -> None:
    try:
        await asyncio.gather(parse("1"), parse("x"), parse("3"))
    except ValueError as exc:
        print("기본 gather 는 첫 예외를 전파:", exc)

    results = await asyncio.gather(
        parse("1"), parse("x"), parse("3"), return_exceptions=True
    )
    print("return_exceptions:", results)

    assert results[0] == 1
    assert isinstance(results[1], ValueError)
    assert results[2] == 3
    assert len(results) == 3

    empty = await asyncio.gather()
    assert empty == []


if __name__ == "__main__":
    asyncio.run(main())
    print("gather 결과 순서는 입력 순서와 같습니다.")
