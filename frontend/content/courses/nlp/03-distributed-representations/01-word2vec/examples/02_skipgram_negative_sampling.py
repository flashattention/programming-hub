"""skip-gram + 네거티브 샘플링을 numpy로 학습한다.

중심 단어 벡터 Win, 문맥 단어 벡터 Wout 을 두고,
진짜 (중심, 문맥) 쌍은 시그모이드를 1로, 무작위 네거티브는 0으로 밀어붙인다.
학습 후 코사인 최근접 이웃과 도메인별 평균 유사도를 확인한다.
"""

from collections import Counter
from pathlib import Path

import numpy as np

CORPUS = [line.split() for line in (Path(__file__).parent.parent / "corpus.txt").read_text(encoding="utf-8").strip().split("\n")]
COUNTS = Counter(w for s in CORPUS for w in s)
VOCAB = sorted(COUNTS)
W2I = {w: i for i, w in enumerate(VOCAB)}
V = len(VOCAB)


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))


def train_sgns(corpus, dim=32, window=2, negatives=5, epochs=25, lr=0.05, seed=0):
    rng = np.random.default_rng(seed)
    Win = rng.normal(0, 0.1, (V, dim))
    Wout = rng.normal(0, 0.1, (V, dim))
    noise = np.array([COUNTS[w] for w in VOCAB], dtype=float) ** 0.75
    noise /= noise.sum()
    losses = []

    for _ in range(epochs):
        total, n = 0.0, 0
        for sent in corpus:
            ids = [W2I[w] for w in sent]
            for i, c in enumerate(ids):
                for j in range(max(0, i - window), min(len(ids), i + window + 1)):
                    if j == i:
                        continue
                    v = Win[c].copy()

                    # 진짜 문맥: 라벨 1
                    o = ids[j]
                    u = Wout[o].copy()
                    p = sigmoid(v @ u)
                    g = (1.0 - p) * lr
                    Win[c] += g * u
                    Wout[o] += g * v
                    total += -np.log(p + 1e-12)
                    n += 1

                    # 가짜 문맥: 라벨 0
                    for neg in rng.choice(V, size=negatives, p=noise):
                        if neg == o:
                            continue
                        u = Wout[neg].copy()
                        p = sigmoid(v @ u)
                        g = -p * lr
                        Win[c] += g * u
                        Wout[neg] += g * v
                        total += -np.log(1.0 - p + 1e-12)
        losses.append(total / n)
    return Win, losses


Win, losses = train_sgns(CORPUS, dim=32, window=2, negatives=5, epochs=25, seed=0)
E = Win / np.clip(np.linalg.norm(Win, axis=1, keepdims=True), 1e-12, None)

print("=== 학습 손실 ===")
for ep in [0, 4, 9, 14, 24]:
    print(f"  에포크 {ep + 1:2d}: {losses[ep]:.3f}")

print("\n=== 최근접 이웃 (코사인) ===")


def neighbors(word, k=5):
    sims = E @ E[W2I[word]]
    order = [j for j in np.argsort(-sims) if j != W2I[word]][:k]
    return [(VOCAB[j], round(float(sims[j]), 3)) for j in order]


for word in ["택배", "환불", "카드", "친절", "문의"]:
    print(f"  {word}: {neighbors(word)}")

DOMAINS = {
    "배송": "택배 배송 도착 지연 조회 기사 주소 예정 변경".split(),
    "환불": "환불 반품 금액 계좌 요청 부족 처리 불량 상품".split(),
    "결제": "카드 결제 승인 취소 포인트 무통장 입금 중복 오류".split(),
    "감정": "친절 빠르 만족 안내 불편 실망 서비스 상담 처리".split(),
}
print("\n=== 단어별 도메인 평균 유사도 ===")
for word in ["택배", "환불", "카드", "친절"]:
    scores = {d: float(np.mean([E[W2I[x]] @ E[W2I[word]] for x in ws if x in W2I])) for d, ws in DOMAINS.items()}
    best = max(scores, key=scores.get)
    print(f"  {word}: " + ", ".join(f"{d} {v:.2f}" for d, v in scores.items()) + f"  → {best}")

print("\n읽는 법: 손실이 1.3 근처에서 평평해도 벡터는 쓸 만합니다.")
print("'문의'처럼 모든 문장에 나오는 단어는 모든 벡터와 가까워지는 허브가 됩니다(서브샘플링이 필요한 이유).")
