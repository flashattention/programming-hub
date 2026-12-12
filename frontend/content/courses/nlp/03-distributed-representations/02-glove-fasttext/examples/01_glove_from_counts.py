"""GloVe: 전역 동시 출현 행렬을 가중 최소제곱으로 분해한다.

목표: w_i · c_j + b_i + c_j' ≈ log X_ij
가중: f(X) = min(1, (X/x_max)^0.75)
학습: AdaGrad. 마지막에 W + C 를 단어 벡터로 사용한다.
"""

from collections import Counter
from pathlib import Path

import numpy as np

CORPUS = [line.split() for line in (Path(__file__).parent.parent / "corpus.txt").read_text(encoding="utf-8").strip().split("\n")]
VOCAB = sorted({w for s in CORPUS for w in s})
W2I = {w: i for i, w in enumerate(VOCAB)}
V = len(VOCAB)


def build_cooc(corpus, window=2):
    X = np.zeros((V, V))
    for sent in corpus:
        ids = [W2I[w] for w in sent]
        for i, c in enumerate(ids):
            for j in range(max(0, i - window), min(len(ids), i + window + 1)):
                if i != j:
                    X[c, ids[j]] += 1
    return X


def glove(X, dim=20, epochs=200, lr=0.05, x_max=100.0, alpha=0.75, seed=0):
    rng = np.random.default_rng(seed)
    W = rng.normal(0, 0.1, (V, dim))
    C = rng.normal(0, 0.1, (V, dim))
    b = np.zeros(V)
    c = np.zeros(V)
    gW, gC, gb, gc = np.ones_like(W), np.ones_like(C), np.ones(V), np.ones(V)

    rows, cols = np.nonzero(X)
    vals = X[rows, cols]
    logs = np.log(vals)
    weights = np.minimum(1.0, (vals / x_max) ** alpha)
    losses = []

    for _ in range(epochs):
        total = 0.0
        for i, j, x, log_x, f in zip(rows, cols, vals, logs, weights):
            err = W[i] @ C[j] + b[i] + c[j] - log_x
            total += f * err * err
            g = 2.0 * f * err

            grad = g * C[j]
            gW[i] += grad * grad
            W[i] -= lr * grad / np.sqrt(gW[i] + 1e-8)

            grad = g * W[i]
            gC[j] += grad * grad
            C[j] -= lr * grad / np.sqrt(gC[j] + 1e-8)

            gb[i] += g * g
            b[i] -= lr * g / np.sqrt(gb[i] + 1e-8)
            gc[j] += g * g
            c[j] -= lr * g / np.sqrt(gc[j] + 1e-8)
        losses.append(total)
    return W + C, losses


X = build_cooc(CORPUS)
rows, cols = np.nonzero(X)
vals = X[rows, cols]
print(f"어휘 {V}개, 비어 있지 않은 동시 출현 쌍 {len(vals)}개")
print("\n=== 가중 함수 f(X) = min(1, (X/100)^0.75) ===")
for x in [1, 2, 8, 48, 100, 200]:
    print(f"  X={x:3d} → f={min(1.0, (x / 100) ** 0.75):.3f}")

E, losses = glove(X)
print("\n=== 학습 손실 ===")
for ep in [0, 49, 99, 149, 199]:
    print(f"  에포크 {ep + 1:3d}: {losses[ep]:.4f}")

En = E / np.clip(np.linalg.norm(E, axis=1, keepdims=True), 1e-12, None)
print("\n=== 최근접 이웃 ===")


def neighbors(word, k=5):
    sims = En @ En[W2I[word]]
    order = [j for j in np.argsort(-sims) if j != W2I[word]][:k]
    return [(VOCAB[j], round(float(sims[j]), 3)) for j in order]


for word in ["택배", "환불", "카드", "친절", "문의"]:
    print(f"  {word}: {neighbors(word)}")

DOMAINS = {
    "배송": "택배 배송 도착 지연 조회 기사 주소 예정 변경 방문 연락".split(),
    "환불": "환불 반품 금액 계좌 요청 부족 처리 불량 상품".split(),
    "결제": "카드 결제 승인 취소 포인트 무통장 입금 중복 오류".split(),
    "감정": "친절 빠르 만족 안내 불편 실망 서비스 상담 처리".split(),
}
print("\n=== 도메인 평균 유사도 ===")
for word in ["택배", "환불", "카드", "친절"]:
    scores = {d: float(np.mean([En[W2I[x]] @ En[W2I[word]] for x in ws if x in W2I])) for d, ws in DOMAINS.items()}
    print(f"  {word}: " + ", ".join(f"{d} {v:+.2f}" for d, v in scores.items()))

print("\n읽는 법: 손실이 거의 0 이어도 과제 성능을 보장하지 않습니다. 이웃과 유사도 상관을 함께 봅니다.")
