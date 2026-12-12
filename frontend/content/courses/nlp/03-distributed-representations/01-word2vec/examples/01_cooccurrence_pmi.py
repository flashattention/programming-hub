"""계수 기반 단어 표현: 동시 출현 행렬과 PPMI.

창 크기 2로 단어 주변의 동시 출현을 세고, PMI로 보정한 뒤
행을 정규화해 코사인 최근접 이웃을 구한다.
word2vec 이전에 쓰던 분포 표현의 출발점을 확인한다.
"""

from collections import Counter
from pathlib import Path

import numpy as np

CORPUS = [line.split() for line in (Path(__file__).parent.parent / "corpus.txt").read_text(encoding="utf-8").strip().split("\n")]
VOCAB = sorted({w for s in CORPUS for w in s})
W2I = {w: i for i, w in enumerate(VOCAB)}
V = len(VOCAB)


def cooccurrence(corpus, window=2):
    X = np.zeros((V, V))
    for sent in corpus:
        ids = [W2I[w] for w in sent]
        for i, c in enumerate(ids):
            for j in range(max(0, i - window), min(len(ids), i + window + 1)):
                if i != j:
                    X[c, ids[j]] += 1
    return X


X = cooccurrence(CORPUS, window=2)
print(f"{len(CORPUS)}문장, 어휘 {V}개, 동시 출현 쌍 {int(X.sum())}개")

pairs = np.dstack(np.unravel_index(np.argsort(-X.ravel())[:8], X.shape))[0]
print("\n=== 가장 자주 함께 나온 쌍 ===")
for i, j in pairs:
    print(f"  {VOCAB[i]:>4} - {VOCAB[j]:<4} {int(X[i, j])}회")

# PMI(i,j) = log( P(i,j) / (P(i)P(j)) ) = log( X_ij * total / (row_i * col_j) )
total = X.sum()
expected = X.sum(axis=0, keepdims=True) * X.sum(axis=1, keepdims=True) / total
pmi = np.log((X + 1e-12) / (expected + 1e-12))
ppmi = np.clip(pmi, 0, None)
np.fill_diagonal(ppmi, 0.0)
P = ppmi / np.clip(np.linalg.norm(ppmi, axis=1, keepdims=True), 1e-12, None)


def neighbors(word, k=5):
    sims = P @ P[W2I[word]]
    order = [j for j in np.argsort(-sims) if j != W2I[word]][:k]
    return [(VOCAB[j], round(float(sims[j]), 3)) for j in order]


print("\n=== PPMI 최근접 이웃 ===")
for word in ["택배", "환불", "카드", "친절", "문의"]:
    print(f"  {word}: {neighbors(word)}")

print("\n=== PMI의 직관 ===")
print("  '문의'는 거의 모든 템플릿에 나오므로 PPMI가 낮아지고, 특정 영역과만 쓰이는 단어가 더 또렷해집니다.")
print("  하지만 행렬은 어휘 수 × 어휘 수입니다. 어휘 10만이면 100억 칸을 다룰 수 없습니다.")
