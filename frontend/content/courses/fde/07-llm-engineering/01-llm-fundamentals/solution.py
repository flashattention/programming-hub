"""정답: 토큰 계산·컨텍스트 자르기·샘플링"""

from __future__ import annotations

import numpy as np
import tiktoken

from hublab import llm

ENC = tiktoken.get_encoding("o200k_base")
IN_PRICE = 1.0
OUT_PRICE = 5.0


def count_tokens(text: str) -> int:
    return len(ENC.encode(text))


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    return input_tokens / 1_000_000 * IN_PRICE + output_tokens / 1_000_000 * OUT_PRICE


def fit_messages(messages: list[dict], max_tokens: int, reserve: int) -> tuple[list[dict], int]:
    budget = max_tokens - reserve
    system = [m for m in messages if m["role"] == "system"]
    rest = [m for m in messages if m["role"] != "system"]
    used = sum(count_tokens(m["content"]) + 4 for m in system)

    kept: list[dict] = []
    for message in reversed(rest):
        cost = count_tokens(message["content"]) + 4
        if kept and used + cost > budget:
            break
        kept.append(message)
        used += cost
    kept.reverse()
    return system + kept, len(rest) - len(kept)


def sample_next(probs: list[float], *, temperature: float = 1.0, top_p: float = 1.0, rng=None) -> tuple[int, list[float]]:
    if temperature <= 0:
        raise ValueError("temperature 는 0보다 커야 합니다")
    if not 0 < top_p <= 1:
        raise ValueError("top_p 는 (0, 1] 범위여야 합니다")

    p = np.asarray(probs, dtype=np.float64)
    p = p / p.sum()

    logits = np.log(p) / temperature
    logits -= logits.max()
    p = np.exp(logits)
    p /= p.sum()

    order = np.argsort(-p)
    kept: list[int] = []
    cumulative = 0.0
    for i in order:
        kept.append(int(i))
        cumulative += float(p[i])
        if cumulative >= top_p:
            break
    final = np.zeros_like(p)
    final[kept] = p[kept]
    final /= final.sum()

    generator = rng if rng is not None else np.random.default_rng()
    index = int(generator.choice(len(final), p=final))
    return index, [float(x) for x in final]


if __name__ == "__main__":
    # 1) 토큰 세기
    assert count_tokens("") == 0
    assert count_tokens("배송") == len(ENC.encode("배송"))
    assert count_tokens("배송 상태를 알려 주세요") > 3

    # 2) 비용 계산
    assert abs(estimate_cost(1_000_000, 0) - 1.0) < 1e-12
    assert abs(estimate_cost(0, 1_000_000) - 5.0) < 1e-12
    assert abs(estimate_cost(1_000, 500) - (1_000 * 1.0 + 500 * 5.0) / 1_000_000) < 1e-12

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
    budget = sys_tokens + last_tokens
    kept, dropped = fit_messages(messages, max_tokens=budget + 200, reserve=200)
    assert kept[0]["role"] == "system"
    assert kept[-1] is messages[-1]
    assert len(kept) + dropped == len(messages)
    assert [m for m in messages if m in kept] == kept

    kept2, dropped2 = fit_messages(messages, max_tokens=sys_tokens + last_tokens + 20, reserve=20)
    assert dropped2 > 0
    assert kept2[0]["role"] == "system" and kept2[-1] is messages[-1]

    # 4) 샘플링
    probs = [0.6, 0.3, 0.1]
    idx, final = sample_next(probs, temperature=0.01)
    assert idx == 0 and final[0] > 0.999
    idx, final = sample_next(probs, top_p=0.85)
    assert abs(sum(final) - 1.0) < 1e-9
    assert final[2] == 0 and final[0] > 0 and final[1] > 0
    _, original = sample_next(probs)
    assert np.allclose(original, probs)
    a = sample_next(probs, temperature=0.8, top_p=0.9, rng=np.random.default_rng(42))[0]
    b = sample_next(probs, temperature=0.8, top_p=0.9, rng=np.random.default_rng(42))[0]
    assert a == b
    try:
        sample_next(probs, temperature=0)
    except ValueError:
        pass
    else:
        raise AssertionError("temperature=0 이면 ValueError 를 내야 합니다")

    # 5) 자른 대화로 Mock LLM 호출
    response = llm.chat(kept, system="당신은 한빛물류 상담원입니다.", mock="[Mock] 확인했습니다.")
    assert response.text and set(response.usage) == {"input_tokens", "output_tokens"}

    print("✅ 모든 테스트 통과!")
