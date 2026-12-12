"""벡터 연산과 임베딩 평가.

학습된 단어 벡터로
1) 유추(a - b + c)를 계산해 보고,
2) 도메인 중심(centroid)과의 유사도로 단어를 분류하며,
3) 정규화 전후의 거리와 코사인 순위가 어떻게 달라지는지 확인한다.
작은 말뭉치에서 유추가 왜 실패하는지도 함께 본다.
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


def train(epochs=20, dim=32, window=2, negatives=5, lr=0.05, seed=0):
    rng = np.random.default_rng(seed)
    Win = rng.normal(0, 0.1, (V, dim))
    Wout = rng.normal(0, 0.1, (V, dim))
    noise = np.array([COUNTS[w] for w in VOCAB], dtype=float) ** 0.75
    noise /= noise.sum()
    for _ in range(epochs):
        for sent in CORPUS:
            ids = [W2I[w] for w in sent]
            for i, c in enumerate(ids):
                for j in range(max(0, i - window), min(len(ids), i + window + 1)):
                    if j == i:
                        continue
                    v = Win[c].copy()
                    for word, y in [(ids[j], 1.0)] + [(int(n), 0.0) for n in rng.choice(V, negatives, p=noise)]:
                        u = Wout[word].copy()
                        p = sigmoid(v @ u)
                        g = (p - y) * lr
                        Win[c] -= g * u
                        Wout[word] -= g * v
    return Win


W = train()
E = W / np.clip(np.linalg.norm(W, axis=1, keepdims=True), 1e-12, None)


def analogy(a, b, c, k=5):
    q = E[W2I[a]] - E[W2I[b]] + E[W2I[c]]
    scores = E @ (q / np.linalg.norm(q))
    out = [(VOCAB[j], round(float(scores[j]), 3)) for j in np.argsort(-scores) if VOCAB[j] not in (a, b, c)]
    return out[:k]


print("=== 벡터 유추 (a - b + c) ===")
for a, b, c in [("카드", "결제", "환불"), ("택배", "배송", "환불"), ("친절", "만족", "불편")]:
    print(f"  {a} - {b} + {c} → {analogy(a, b, c, 3)}")
print("  → 말뭉치에 없는 관계는 만들어지지 않습니다. 작은 예제에서는 자기 자신이나 가까운 단어가 다시 나오기 쉽습니다.")

DOMAINS = {
    "배송": "택배 배송 도착 지연 조회 기사 주소 예정 변경".split(),
    "환불": "환불 반품 금액 계좌 요청 부족 처리 불량 상품".split(),
    "결제": "카드 결제 승인 취소 포인트 무통장 입금 중복 오류".split(),
    "감정": "친절 빠르 만족 안내 불편 실망 서비스 상담 처리".split(),
}
centroids = {d: np.mean([E[W2I[w]] for w in ws if w in W2I], axis=0) for d, ws in DOMAINS.items()}
centroids = {d: c / np.linalg.norm(c) for d, c in centroids.items()}

print("\n=== 도메인 중심과의 유사도로 분류 ===")
for word in ["택배", "환불", "카드", "친절", "지연", "포인트"]:
    scores = {d: float(E[W2I[word]] @ c) for d, c in centroids.items()}
    pred = max(scores, key=scores.get)
    print(f"  {word:>3} → {pred:<2}  " + " ".join(f"{d} {v:+.2f}" for d, v in scores.items()))

print("\n=== 정규화와 거리 ===")
raw = W[W2I["택배"]]
print(f"  '택배' 벡터의 L2 크기: {np.linalg.norm(raw):.3f}")
print(f"  '택배'와 '배송'의 코사인: {E[W2I['택배']] @ E[W2I['배송']]:.3f}")
print(f"  '택배'와 '환불'의 코사인: {E[W2I['택배']] @ E[W2I['환불']]:.3f}")
print(f"  유클리드 거리(정규화 전): {np.linalg.norm(W[W2I['택배']] - W[W2I['환불']]):.3f}")
print("  → 크기는 빈도에 좌우됩니다. 의미 비교에는 방향(코사인)을 쓰고, 검색 인덱스는 미리 정규화합니다.")
