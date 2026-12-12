"""정답: 비용 계산·모델 라우팅·재시도·캐시 분리"""

from __future__ import annotations

HARD_KEYWORDS = ["환불", "예외", "비교", "계약", "법", "보상"]


def estimate_cost(input_tokens: int, output_tokens: int, price_in: float, price_out: float, cached_input: int = 0, cache_ratio: float = 0.1) -> float:
    cached_input = max(0, min(cached_input, input_tokens))
    uncached = input_tokens - cached_input
    return (uncached * price_in + cached_input * price_in * cache_ratio + output_tokens * price_out) / 1_000_000


def choose_model(question: str) -> str:
    return "large" if any(keyword in question for keyword in HARD_KEYWORDS) else "small"


def retry_call(fn, *, attempts: int = 3, base: float = 0.1, cap: float = 2.0, sleeper=None, retry_on: tuple[type[Exception], ...] = (TimeoutError, ConnectionError)):
    waited: list[float] = []
    for index in range(attempts):
        try:
            return fn(), index + 1, waited
        except retry_on:
            if index == attempts - 1:
                raise
            delay = min(cap, base * (2**index))
            waited.append(delay)
            if sleeper is not None:
                sleeper(delay)
    raise AssertionError("도달할 수 없는 경로")


def split_prompt(prompt: str, marker: str = "\n# 질문\n") -> tuple[str, str]:
    if marker not in prompt:
        return prompt, ""
    stable, dynamic = prompt.split(marker, 1)
    return stable, dynamic


if __name__ == "__main__":
    # 1) 비용
    assert abs(estimate_cost(1_000_000, 0, 1.0, 5.0) - 1.0) < 1e-12
    assert abs(estimate_cost(0, 1_000_000, 1.0, 5.0) - 5.0) < 1e-12
    assert abs(estimate_cost(1_000_000, 0, 1.0, 5.0, cached_input=1_000_000) - 0.1) < 1e-12
    assert abs(estimate_cost(1_000, 500, 3.0, 15.0) - (1_000 * 3.0 + 500 * 15.0) / 1_000_000) < 1e-12

    # 2) 라우팅
    assert choose_model("HB-8001 배송 조회") == "small"
    assert choose_model("환불이 가능한가요?") == "large"
    assert choose_model("계약서의 보상 조항을 비교해 줘") == "large"
    assert choose_model("오늘 날씨") == "small"

    # 3) 재시도
    calls: list[int] = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise TimeoutError("try again")
        return "ok"

    delays: list[float] = []
    result, used, waited = retry_call(flaky, attempts=3, base=0.1, cap=2.0, sleeper=delays.append)
    assert result == "ok" and used == 3
    assert waited == [0.1, 0.2] and delays == [0.1, 0.2]

    always_calls: list[int] = []

    def always_fail():
        always_calls.append(1)
        raise ConnectionError("down")

    try:
        retry_call(always_fail, attempts=3, base=0.5, cap=1.0)
    except ConnectionError:
        pass
    else:
        raise AssertionError("모든 재시도가 실패하면 예외를 올려야 합니다")
    assert len(always_calls) == 3
    assert retry_call(lambda: "ok", attempts=3)[1] == 1

    bad_calls: list[int] = []

    def bad():
        bad_calls.append(1)
        raise ValueError("do not retry")

    try:
        retry_call(bad, attempts=5)
    except ValueError:
        pass
    else:
        raise AssertionError("재시도 대상이 아닌 예외는 즉시 올려야 합니다")
    assert len(bad_calls) == 1

    # 4) 캐시 분리
    prompt = "역할과 규칙\n# 질문\n오늘 배송 있나요?"
    stable, dynamic = split_prompt(prompt)
    assert stable == "역할과 규칙" and dynamic == "오늘 배송 있나요?"
    assert split_prompt("마커 없음") == ("마커 없음", "")
    assert split_prompt("\n# 질문\n첫 줄부터 가변") == ("", "첫 줄부터 가변")

    print("✅ 모든 테스트 통과!")
