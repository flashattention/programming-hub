"""과제: 토큰 계산·컨텍스트 자르기·샘플링을 직접 구현하세요.

한빛물류 상담봇의 요청 비용과 컨텍스트를 관리하는 작은 모듈을 완성합니다.

1. count_tokens(text)
   - o200k_base 인코딩으로 토큰 수를 반환합니다.

2. estimate_cost(input_tokens, output_tokens)
   - 가정 단가: 입력 $1 / 100만 토큰, 출력 $5 / 100만 토큰
   - 달러(float)를 반환합니다.

3. fit_messages(messages, max_tokens, reserve)
   - messages 는 {"role": ..., "content": ...} 의 리스트입니다.
   - 출력용으로 reserve 토큰을 비워 두고, 나머지 예산에 맞게 **최근 메시지부터** 남깁니다.
   - role == "system" 인 메시지는 항상 남깁니다(맨 앞 순서 유지).
   - 가장 최근의 비-system 메시지는 예산을 넘더라도 반드시 남깁니다(현재 질문이므로).
   - 반환: (남긴 메시지 리스트, 버린 메시지 수)
   - 메시지 비용은 본문 토큰 + 4 로 계산합니다.

4. sample_next(probs, temperature=1.0, top_p=1.0, rng=None)
   - probs: 확률 리스트(합이 1).
   - temperature 로 확률을 변형하고, top-p 로 후보를 자른 뒤 하나를 뽑습니다.
   - 반환: (뽑힌 인덱스 int, 최종 확률 리스트[float])
   - rng 를 주면 그 난수 생성기를 쓰고, 없으면 np.random.default_rng() 를 씁니다.
   - temperature <= 0 이면 ValueError 를 냅니다.
   - top-p 는 "확률 높은 순서로 누적해 top_p 이상이 되는 지점까지" 남깁니다.

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import numpy as np
import tiktoken

from hublab import llm

ENC = tiktoken.get_encoding("o200k_base")
IN_PRICE = 1.0    # 달러 / 100만 입력 토큰 (가정)
OUT_PRICE = 5.0   # 달러 / 100만 출력 토큰 (가정)


def count_tokens(text: str) -> int:
    # TODO 1: 실제 인코딩으로 토큰 수를 세세요.
    return 0


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    # TODO 2: 토큰 수에 단가를 곱해 달러로 환산하세요.
    return 0.0


def fit_messages(messages: list[dict], max_tokens: int, reserve: int) -> tuple[list[dict], int]:
    # TODO 3: 시스템 메시지는 유지하고, 최근 메시지부터 예산에 맞게 채우세요.
    return list(messages), 0


def sample_next(probs: list[float], *, temperature: float = 1.0, top_p: float = 1.0, rng=None) -> tuple[int, list[float]]:
    # TODO 4: temperature → top-p → 샘플링 순서로 구현하세요.
    return 0, list(probs)


if __name__ == "__main__":
    try:
        # 1) 토큰 세기
        assert count_tokens("") == 0, "빈 문자열의 토큰 수는 0입니다"
        assert count_tokens("배송") == len(ENC.encode("배송")), "tiktoken 인코딩 결과와 같아야 합니다"
        assert count_tokens("배송 상태를 알려 주세요") > 3, "한국어 문장은 여러 토큰으로 나뉩니다"

        # 2) 비용 계산
        assert abs(estimate_cost(1_000_000, 0) - 1.0) < 1e-12, "입력 100만 토큰은 $1 입니다"
        assert abs(estimate_cost(0, 1_000_000) - 5.0) < 1e-12, "출력 100만 토큰은 $5 입니다"
        assert abs(estimate_cost(1_000, 500) - (1_000 * 1.0 + 500 * 5.0) / 1_000_000) < 1e-12, "입력·출력을 각각 계산해 더하세요"

        # 3) 컨텍스트 자르기
        messages = [
            {"role": "system", "content": "당신은 한빛물류 상담원입니다."},
            {"role": "user", "content": "첫 번째 질문입니다. " + "가" * 30},
            {"role": "assistant", "content": "첫 번째 답변입니다. " + "나" * 30},
            {"role": "user", "content": "두 번째 질문입니다. " + "다" * 30},
            {"role": "assistant", "content": "두 번째 답변입니다. " + "라" * 30},
            {"role": "user", "content": "마지막 질문입니다."},
        ]
        sys_tokens = count_tokens(messages[0]["content"]) + 4
        last_tokens = count_tokens(messages[-1]["content"]) + 4
        # 시스템 + 마지막 메시지만 들어가는 예산
        budget = sys_tokens + last_tokens
        kept, dropped = fit_messages(messages, max_tokens=budget + 200, reserve=200)
        assert kept[0]["role"] == "system", "시스템 메시지는 항상 맨 앞에 남아야 합니다"
        assert kept[-1] is messages[-1], "가장 최근 메시지는 반드시 남아야 합니다"
        assert len(kept) + dropped == len(messages), "남긴 수 + 버린 수 = 전체 수 여야 합니다"
        assert [m for m in messages if m in kept] == kept, "남긴 메시지의 원래 순서가 유지되어야 합니다"

        kept2, dropped2 = fit_messages(messages, max_tokens=sys_tokens + last_tokens + 20, reserve=20)
        assert dropped2 > 0, "예산이 작으면 오래된 메시지를 버려야 합니다"
        assert kept2[0]["role"] == "system" and kept2[-1] is messages[-1], "시스템과 최근 메시지는 남아야 합니다"

        # 4) 샘플링
        probs = [0.6, 0.3, 0.1]
        idx, final = sample_next(probs, temperature=0.01)
        assert idx == 0 and final[0] > 0.999, "temperature 가 아주 낮으면 가장 확률 높은 토큰이 뽑힙니다"
        idx, final = sample_next(probs, top_p=0.85)
        assert abs(sum(final) - 1.0) < 1e-9, "최종 확률의 합은 1 이어야 합니다"
        assert final[2] == 0 and final[0] > 0 and final[1] > 0, "top-p=0.85 는 상위 두 후보만 남깁니다"
        _, original = sample_next(probs)
        assert np.allclose(original, probs), "temperature=1, top-p=1 이면 분포가 그대로여야 합니다"
        a = sample_next(probs, temperature=0.8, top_p=0.9, rng=np.random.default_rng(42))[0]
        b = sample_next(probs, temperature=0.8, top_p=0.9, rng=np.random.default_rng(42))[0]
        assert a == b, "같은 시드의 난수 생성기를 쓰면 결과가 같아야 합니다"
        try:
            sample_next(probs, temperature=0)
        except ValueError:
            pass
        else:
            raise AssertionError("temperature=0 이면 ValueError 를 내야 합니다")

        # 5) 자른 대화로 Mock LLM 호출
        response = llm.chat(kept, system="당신은 한빛물류 상담원입니다.", mock="[Mock] 확인했습니다.")
        assert response.text and set(response.usage) == {"input_tokens", "output_tokens"}, "usage 에 입력·출력 토큰이 있어야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
