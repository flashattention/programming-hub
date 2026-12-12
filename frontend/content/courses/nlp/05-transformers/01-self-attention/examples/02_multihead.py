"""멀티 헤드 어텐션의 분할·결합과 헤드별 패턴.

d_model=8 을 2개 헤드로 나눕니다. 각 헤드는 4차원 부분 공간에서
독립적으로 어텐션을 수행하고, 마지막에 결합됩니다.
"""

import numpy as np

np.set_printoptions(precision=3, suppress=True)


def softmax(x, axis=-1):
    x = x - x.max(axis=axis, keepdims=True)
    e = np.exp(x)
    return e / e.sum(axis=axis, keepdims=True)


def split_heads(X, n_heads):
    B, T, D = X.shape
    d = D // n_heads
    return X.reshape(B, T, n_heads, d).transpose(0, 2, 1, 3)


def merge_heads(X):
    B, h, T, d = X.shape
    return X.transpose(0, 2, 1, 3).reshape(B, T, h * d)


def head_attention(Q, K, V):
    d = Q.shape[-1]
    scores = Q @ K.transpose(0, 1, 3, 2) / np.sqrt(d)
    w = softmax(scores, axis=-1)
    return w @ V, w


T, D, H = 4, 8, 2
rng = np.random.default_rng(0)
X = rng.normal(size=(1, T, D))

Wq = rng.normal(size=(D, D)) * 0.3
Wk = rng.normal(size=(D, D)) * 0.3
Wv = rng.normal(size=(D, D)) * 0.3
Q, K, V = X @ Wq, X @ Wk, X @ Wv

q, k, v = split_heads(Q, H), split_heads(K, H), split_heads(V, H)
print("입력 X:", X.shape)
print("분할 후 q:", q.shape, "(배치, 헤드, 길이, 헤드 차원)")

out_h, w = head_attention(q, k, v)
print("헤드별 출력:", out_h.shape)
for h in range(H):
    print(f"\n헤드 {h} 어텐션 (각 행에서 가장 큰 위치):", w[0, h].argmax(axis=1))
    print(w[0, h])

merged = merge_heads(out_h)
print("\n결합 후:", merged.shape)
print("결합이 원래 순서를 보존하는지 확인:",
      np.allclose(merge_heads(split_heads(X, H)), X))

# 헤드가 서로 다른 패턴을 보는지: 가중치 행렬의 차이
diff = np.abs(w[0, 0] - w[0, 1]).mean()
print(f"두 헤드 가중치의 평균 절대 차이: {diff:.4f} (0보다 크면 서로 다른 패턴)")

# 헤드 하나를 평균 내는 것과 멀티 헤드 결합은 다르다
print("\n멀티 헤드 출력의 첫 토큰:", merged[0, 0])
print("헤드 평균 출력의 첫 토큰:", out_h[0, :, 0].mean(axis=0))
