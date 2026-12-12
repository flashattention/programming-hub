"""샘플링 이해하기 — temperature 와 top-p 가 후보를 어떻게 바꾸는지 계산합니다.

모델은 매 단계에서 다음 토큰의 확률 분포를 냅니다.
- temperature 는 분포의 뾰족함(엔트로피)을 조절합니다.
- top-p 는 누적 확률 기준으로 후보를 잘라 냅니다.

여기서는 "네 / 아니요 / 확인 중 / 모르겠습니다 / 죄송합니다" 다섯 후보에 대한
작은 분포를 직접 만들어 계산합니다. 실제 모델은 수만 개의 어휘에 대해 같은 일을 합니다.
"""

from __future__ import annotations

import numpy as np

WORDS = ["네", "아니요", "확인 중", "모르겠습니다", "죄송합니다"]
PROBS = np.array([0.45, 0.25, 0.15, 0.10, 0.05])


def apply_temperature(probs: np.ndarray, temperature: float) -> np.ndarray:
    """확률을 로짓으로 바꿔 temperature 로 나눈 뒤 다시 softmax 합니다."""
    if temperature <= 0:
        raise ValueError("temperature 는 0보다 커야 합니다")
    logits = np.log(probs) / temperature
    logits -= logits.max()
    e = np.exp(logits)
    return e / e.sum()


def apply_top_p(probs: np.ndarray, top_p: float) -> np.ndarray:
    """확률 높은 순서로 누적해 top_p 를 넘는 지점까지만 남기고 재정규화합니다."""
    if not 0 < top_p <= 1:
        raise ValueError("top_p 는 (0, 1] 범위여야 합니다")
    order = np.argsort(-probs)
    kept: list[int] = []
    cumulative = 0.0
    for i in order:
        kept.append(int(i))
        cumulative += float(probs[i])
        if cumulative >= top_p:
            break
    out = np.zeros_like(probs)
    out[kept] = probs[kept]
    return out / out.sum()


def show(title: str, probs: np.ndarray) -> None:
    pairs = ", ".join(f"{w} {p:.3f}" for w, p in zip(WORDS, probs, strict=True) if p > 0)
    print(f"{title:28s} {pairs}")


print("원래 분포")
show("temperature=1.0", PROBS)
print()

print("temperature 만 바꾸기 (top-p 없음)")
for t in (0.3, 0.7, 1.5):
    show(f"temperature={t}", apply_temperature(PROBS, t))
print()

print("top-p 만 바꾸기 (temperature=1.0)")
for p in (0.5, 0.85, 1.0):
    show(f"top-p={p}", apply_top_p(PROBS, p))
print()

print("temperature=0.7, top-p=0.9 조합")
combo = apply_top_p(apply_temperature(PROBS, 0.7), 0.9)
show("최종 분포", combo)

# 같은 분포에서 여러 번 뽑으면 결과가 달라집니다.
rng = np.random.default_rng(7)
draws = rng.choice(len(WORDS), size=20, p=combo)
counts = {w: int((draws == i).sum()) for i, w in enumerate(WORDS)}
print("\n20회 샘플링 결과:", {k: v for k, v in counts.items() if v})

print("\n정리")
print("- 추출·분류에는 temperature 를 0에 가깝게 두어 흔들림을 줄입니다.")
print("- 창의적 작성에는 temperature 를 올리되, 사실 확인은 별도로 합니다.")
print("- temperature 와 top-p 를 동시에 크게 바꾸면 원인을 분리하기 어렵습니다.")
