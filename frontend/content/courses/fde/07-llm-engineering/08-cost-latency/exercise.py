"""과제: 비용 계산·모델 라우팅·재시도·캐시 분리를 구현하세요.

1. estimate_cost(input_tokens, output_tokens, price_in, price_out, cached_input=0, cache_ratio=0.1)
   - 단가는 $/100만 토큰입니다.
   - 캐시된 입력 토큰은 price_in * cache_ratio 로 계산합니다.
   - 달러(float)를 반환합니다.

2. choose_model(question) -> "small" | "large"
   - 아래 HARD_KEYWORDS 중 하나라도 질문에 있으면 "large", 아니면 "small".

3. retry_call(fn, *, attempts=3, base=0.1, cap=2.0, sleeper=None, retry_on=(TimeoutError, ConnectionError))
   - fn() 을 호출하고 성공하면 (결과, 사용한 시도 수, 대기 목록) 을 반환합니다.
   - retry_on 예외가 나면 마지막 시도가 아닌 경우
     delay = min(cap, base * 2**시도인덱스) 를 계산해 sleeper(delay) 를 호출하고 재시도합니다.
     (sleeper 가 None 이면 실제로 기다리지 않습니다.)
   - 마지막 시도에서도 실패하면 예외를 그대로 올립니다.
   - retry_on 에 없는 예외는 즉시 올립니다(재시도하지 않음).
   - 반환의 대기 목록에는 실제로 sleeper 에 넘긴 delay 만 담습니다.

4. split_prompt(prompt, marker="\\n# 질문\\n") -> (stable_prefix, dynamic_part)
   - marker 를 기준으로 앞(안정 접두사)과 뒤(가변 부분)를 나눕니다.
   - marker 가 없으면 (prompt, "") 를 반환합니다.
   - 안정 접두사는 캐시 후보가 되고, 가변 부분은 매 요청 바뀝니다.

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

HARD_KEYWORDS = ["환불", "예외", "비교", "계약", "법", "보상"]


def estimate_cost(input_tokens: int, output_tokens: int, price_in: float, price_out: float, cached_input: int = 0, cache_ratio: float = 0.1) -> float:
    # TODO 1
    return 0.0


def choose_model(question: str) -> str:
    # TODO 2
    return "small"


def retry_call(fn, *, attempts: int = 3, base: float = 0.1, cap: float = 2.0, sleeper=None, retry_on: tuple[type[Exception], ...] = (TimeoutError, ConnectionError)):
    # TODO 3
    return fn(), 1, []


def split_prompt(prompt: str, marker: str = "\n# 질문\n") -> tuple[str, str]:
    # TODO 4
    return prompt, ""


if __name__ == "__main__":
    try:
        # 1) 비용
        assert abs(estimate_cost(1_000_000, 0, 1.0, 5.0) - 1.0) < 1e-12, "입력 100만 토큰의 비용을 계산하세요"
        assert abs(estimate_cost(0, 1_000_000, 1.0, 5.0) - 5.0) < 1e-12
        assert abs(estimate_cost(1_000_000, 0, 1.0, 5.0, cached_input=1_000_000) - 0.1) < 1e-12
        assert abs(estimate_cost(1_000, 500, 3.0, 15.0) - (1_000 * 3.0 + 500 * 15.0) / 1_000_000) < 1e-12

        # 2) 라우팅
        assert choose_model("HB-8001 배송 조회") == "small", "어려운 키워드가 없으면 small 이어야 합니다"
        assert choose_model("환불이 가능한가요?") == "large", "HARD_KEYWORDS 가 있으면 large 여야 합니다"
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
        assert result == "ok" and used == 3, f"2회 실패 후 3번째에 성공해야 합니다 (현재 {used}회)"
        assert waited == [0.1, 0.2] and delays == [0.1, 0.2], "지수 백오프 간격이 틀렸습니다"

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
        assert len(always_calls) == 3, "attempts 만큼만 호출해야 합니다"
        assert retry_call(lambda: "ok", attempts=3)[1] == 1, "성공하면 시도 1회"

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
        assert len(bad_calls) == 1, "ValueError 는 재시도하지 않습니다"

        # 4) 캐시 분리
        prompt = "역할과 규칙\n# 질문\n오늘 배송 있나요?"
        stable, dynamic = split_prompt(prompt)
        assert stable == "역할과 규칙" and dynamic == "오늘 배송 있나요?", f"분리 결과: {stable!r}, {dynamic!r}"
        assert split_prompt("마커 없음") == ("마커 없음", "")
        assert split_prompt("\n# 질문\n첫 줄부터 가변") == ("", "첫 줄부터 가변"), "접두사가 비어도 동작해야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
