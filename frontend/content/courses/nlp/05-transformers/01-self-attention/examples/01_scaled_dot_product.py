"""셀프 어텐션의 계산을 작은 숫자로 따라갑니다.

1) QKᵀ → 스케일 → softmax → V 가중 합
2) √d_k 스케일이 소프트맥스 분포에 미치는 영향
3) 인과 마스크가 미래 토큰을 가리는지 확인
"""

import numpy as np

np.set_printoptions(precision=3, suppress=True)


def softmax(x, axis=-1):
    x = x - x.max(axis=axis, keepdims=True)
    e = np.exp(x)
    return e / e.sum(axis=axis, keepdims=True)


def attention(Q, K, V, mask=None):
    d_k = Q.shape[-1]
    scores = Q @ K.transpose(0, 2, 1) / np.sqrt(d_k)
    if mask is not None:
        scores = np.where(mask, scores, -1e9)
    weights = softmax(scores, axis=-1)
    return weights @ V, weights


print("=== 1. 손으로 계산하는 어텐션 ===")
X = np.array([[[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]])  # (1, 3, 2)
Wq = np.array([[1.0, 0.2], [0.1, 1.0]])
Wk = np.array([[0.9, 0.0], [0.2, 0.8]])
Wv = np.array([[1.0, 0.0], [0.0, 1.0]])
Q, K, V = X @ Wq, X @ Wk, X @ Wv
out, w = attention(Q, K, V)
print("Q:\n", Q[0])
print("K:\n", K[0])
print("어텐션 가중치 (행의 합 = 1):\n", w[0])
print("행 합:", w[0].sum(axis=1))
print("출력:\n", out[0])

print("\n=== 2. 스케일이 분포를 바꾼다 ===")
rng = np.random.default_rng(0)
for d in (4, 64, 256):
    q = rng.normal(size=(1, 1, d))
    k = rng.normal(size=(1, 8, d))
    raw = (q @ k.transpose(0, 2, 1))[0, 0]
    scaled = raw / np.sqrt(d)
    p_raw = softmax(raw)
    p_scaled = softmax(scaled)
    print(f"d_k={d:3d}  점수 표준편차 {raw.std():5.1f}  "
          f"최대 가중치(스케일 전) {p_raw.max():.3f}  "
          f"최대 가중치(스케일 후) {p_scaled.max():.3f}")

print("\n=== 3. 인과 마스크 ===")
T = 5
mask = np.tril(np.ones((T, T), dtype=bool))
rng = np.random.default_rng(1)
Q = rng.normal(size=(1, T, 8))
K = rng.normal(size=(1, T, 8))
V = rng.normal(size=(1, T, 8))
_, w_causal = attention(Q, K, V, mask)
print("가중치:\n", w_causal[0])
print("미래 위치의 가중치 합(모두 0이어야 함):",
      round(float(w_causal[0][np.triu(np.ones((T, T)), k=1) == 1].sum()), 6))

# 미래 토큰의 값을 바꿔도 과거 출력이 변하지 않는지 확인
V2 = V.copy()
V2[:, 4, :] += 100.0
out1, _ = attention(Q, K, V, mask)
out2, _ = attention(Q, K, V2, mask)
print("마지막 토큰을 바꾼 뒤 앞 4개 출력의 최대 변화:",
      round(float(np.abs(out1[0, :4] - out2[0, :4]).max()), 6))
print("마지막 토큰 출력의 변화(영향을 받아야 함):",
      round(float(np.abs(out1[0, 4] - out2[0, 4]).max()), 3))
