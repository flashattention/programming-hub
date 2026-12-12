"""임베딩 평가: 유사도 상관, 유추, 최근접 이웃.

사람이 매긴 단어 쌍 점수와 코사인의 스피어만 순위 상관을 계산하고,
GloVe 벡터의 유추 결과를 확인한다. 마지막으로 '문의' 같은 허브 단어를 찾는다.
"""

import numpy as np
from collections import Counter
from pathlib import Path

CORPUS = [line.split() for line in (Path(__file__).parent.parent / "corpus.txt").read_text(encoding="utf-8").strip().split("\n")]
VOCAB = sorted({w for s in CORPUS for w in s})
W2I = {w: i for i, w in enumerate(VOCAB)}
V = len(VOCAB)
X = np.zeros((V, V))
for sent in CORPUS:
    ids = [W2I[w] for w in sent]
    for i, c in enumerate(ids):
        for j in range(max(0, i - 2), min(len(ids), i + 3)):
            if i != j:
                X[c, ids[j]] += 1

rows, cols = np.nonzero(X)
vals = X[rows, cols]
logs = np.log(vals)
weights = np.minimum(1.0, (vals / 100.0) ** 0.75)
rng = np.random.default_rng(0)
W = rng.normal(0, 0.1, (V, 20))
C = rng.normal(0, 0.1, (V, 20))
b, c = np.zeros(V), np.zeros(V)
gW, gC, gb, gc = np.ones_like(W), np.ones_like(C), np.ones(V), np.ones(V)
for _ in range(200):
    for i, j, log_x, f in zip(rows, cols, logs, weights):
        err = W[i] @ C[j] + b[i] + c[j] - log_x
        g = 2 * f * err
        for arr, acc, idx, grad in [(W, gW, i, g * C[j]), (C, gC, j, g * W[i])]:
            acc[idx] += grad * grad
            arr[idx] -= 0.05 * grad / np.sqrt(acc[idx] + 1e-8)
        gb[i] += g * g; b[i] -= 0.05 * g / np.sqrt(gb[i] + 1e-8)
        gc[j] += g * g; c[j] -= 0.05 * g / np.sqrt(gc[j] + 1e-8)
E = W + C
E /= np.linalg.norm(E, axis=1, keepdims=True)


def rankdata(x):
    order = np.argsort(x)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(len(x))
    return ranks


def spearman(a, b):
    ra, rb = rankdata(np.asarray(a)), rankdata(np.asarray(b))
    return float(np.corrcoef(ra, rb)[0, 1])


# 사람이 1~5점으로 매긴 유사도 (예시 평가 세트)
PAIRS = [
    ("배송", "택배", 4.8), ("배송", "도착", 4.2), ("배송", "환불", 2.3),
    ("환불", "반품", 4.7), ("환불", "금액", 4.0), ("환불", "카드", 2.5),
    ("카드", "결제", 4.9), ("카드", "승인", 4.3), ("카드", "택배", 2.0),
    ("친절", "만족", 4.6), ("친절", "빠르", 4.1), ("친절", "불편", 1.8),
    ("택배", "기사", 4.5), ("반품", "계좌", 3.9), ("결제", "포인트", 3.8),
]
human = [p[2] for p in PAIRS]
model = [float(E[W2I[a]] @ E[W2I[b]]) for a, b, _ in PAIRS]
print(f"=== 유사도 상관 (쌍 {len(PAIRS)}개) ===")
print(f"  스피어만 상관: {spearman(human, model):.3f}")
for (a, b, h), m in zip(PAIRS, model):
    print(f"  {a:3}-{b:3} 사람 {h:.1f}  모델 {m:+.3f}")

print("\n=== 유추 (a - b + c) ===")


def analogy(a, b, c, k=4):
    q = E[W2I[a]] - E[W2I[b]] + E[W2I[c]]
    q /= np.linalg.norm(q)
    scores = E @ q
    return [(VOCAB[j], round(float(scores[j]), 3)) for j in np.argsort(-scores) if VOCAB[j] not in (a, b, c)][:k]


for a, b, c in [("택배", "배송", "환불"), ("카드", "결제", "배송"), ("친절", "만족", "불편")]:
    print(f"  {a} - {b} + {c} → {analogy(a, b, c)}")

print("\n=== 허브 단어 찾기 ===")
# 각 단어가 다른 단어들과 갖는 평균 코사인. 모든 단어와 비슷하면 허브다.
mean_sim = (E @ E.T).mean(axis=1)
for i in np.argsort(-mean_sim)[:5]:
    print(f"  {VOCAB[i]:3}: 평균 유사도 {mean_sim[i]:.3f}")
print("  → 여러 도메인 문장에 반복 등장하는 단어가 허브 후보입니다. 흔한 단어가 벡터 공간을 지배하지 않도록 서브샘플링이나 IDF 가중이 필요합니다.")
