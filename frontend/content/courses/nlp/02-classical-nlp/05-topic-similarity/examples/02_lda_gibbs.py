"""LDA: 붕괴 깁스 샘플링으로 문서 묶음의 숨은 주제를 찾는다.

각 단어에 주제를 하나씩 배정한 상태에서 시작해, 다른 단어의 배정은 고정하고
한 단어씩 주제를 다시 뽑는다. 수렴 후 주제별 단어 분포(phi)와 문서별 주제 비율(theta)을 계산한다.
"""

from pathlib import Path

import numpy as np

DOCS = [line.split() for line in (Path(__file__).parent.parent / "documents.txt").read_text(encoding="utf-8").strip().split("\n")]
VOCAB = sorted({w for d in DOCS for w in d})
W2I = {w: i for i, w in enumerate(VOCAB)}
V = len(VOCAB)


def lda_gibbs(docs, K=3, alpha=0.1, beta=0.01, iterations=300, seed=42):
    rng = np.random.default_rng(seed)
    n_dk = np.zeros((len(docs), K))          # 문서 × 주제 단어 수
    n_kw = np.zeros((K, V))                  # 주제 × 단어 수
    n_k = np.zeros(K)                        # 주제별 전체 단어 수
    z = [[int(rng.integers(K)) for _ in doc] for doc in docs]
    for d, doc in enumerate(docs):
        for i, w in enumerate(doc):
            k = z[d][i]
            wi = W2I[w]
            n_dk[d, k] += 1; n_kw[k, wi] += 1; n_k[k] += 1

    history = []
    for it in range(iterations):
        for d, doc in enumerate(docs):
            for i, w in enumerate(doc):
                wi = W2I[w]
                k = z[d][i]
                n_dk[d, k] -= 1; n_kw[k, wi] -= 1; n_k[k] -= 1
                p = (n_dk[d] + alpha) * (n_kw[:, wi] + beta) / (n_k + beta * V)
                k = int(rng.choice(K, p=p / p.sum()))
                z[d][i] = k
                n_dk[d, k] += 1; n_kw[k, wi] += 1; n_k[k] += 1
        if (it + 1) % 50 == 0:
            phi = (n_kw + beta) / (n_k[:, None] + beta * V)
            theta = (n_dk + alpha) / (n_dk.sum(axis=1, keepdims=True) + K * alpha)
            ll = sum(np.log(theta[d] @ phi[:, W2I[w]] + 1e-12) for d, doc in enumerate(docs) for w in doc)
            history.append((it + 1, ll / sum(map(len, docs))))

    phi = (n_kw + beta) / (n_k[:, None] + beta * V)
    theta = (n_dk + alpha) / (n_dk.sum(axis=1, keepdims=True) + K * alpha)
    return phi, theta, z, history


phi, theta, z, history = lda_gibbs(DOCS, K=3, iterations=300, seed=7)

print("=== 반복에 따른 단어당 평균 로그 우도 ===")
for it, ll in history:
    print(f"{it:4d}회: {ll:+.3f}")

print("\n=== 주제별 상위 단어 ===")
for k in range(3):
    order = np.argsort(-phi[k])[:6]
    print(f"주제 {k}: " + ", ".join(f"{VOCAB[j]}({phi[k, j]:.3f})" for j in order))

print("\n=== 문서별 주제 비율 (theta) ===")
for d, row in enumerate(theta):
    print(f"문서 {d + 1:2d}: " + "  ".join(f"주제{k} {row[k]:.2f}" for k in range(3)) + f"   {' '.join(DOCS[d])[:26]}")

print("\n=== 주제 번호는 실행마다 바뀔 수 있습니다 ===")
print("K=3 은 사람이 읽기 위한 선택입니다. 주제 품질은 상위 단어를 직접 읽어 판단합니다.")
