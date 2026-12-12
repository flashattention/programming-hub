"""예제 3: 세마포어로 동시성을 제한한 비동기 대량 호출"""

import asyncio

from hublab import llm


def mock_reply(messages) -> str:
    text = messages[-1]["content"]
    return f"요약: {text[:20]}"


async def summarize(text: str, semaphore: asyncio.Semaphore) -> str:
    async with semaphore:
        response = await asyncio.to_thread(llm.chat, text, mock=mock_reply)
        return response.text


async def summarize_all(texts: list[str], concurrency: int = 3) -> list[str]:
    semaphore = asyncio.Semaphore(concurrency)
    return await asyncio.gather(*(summarize(text, semaphore) for text in texts))


async def main() -> None:
    texts = [
        "주문이 하루 늦게 도착했습니다. 보상 정책을 안내해 주세요.",
        "환불 신청 후 언제 입금되는지 궁금합니다.",
        "배송지 주소를 변경하고 싶습니다.",
        "쿠폰이 적용되지 않아 다시 문의드립니다.",
        "상품이 파손되어 교환을 요청합니다.",
    ]
    results = await summarize_all(texts, concurrency=2)
    for result in results:
        print(result)
    print("입력 순서 보존:", results[0].startswith("요약: 주문이"))
    assert len(results) == len(texts)


if __name__ == "__main__":
    asyncio.run(main())
