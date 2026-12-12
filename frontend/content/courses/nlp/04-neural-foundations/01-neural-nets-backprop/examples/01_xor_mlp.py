"""XOR: 퍼셉트론은 못 풀고, 은닉층이 있는 MLP는 푼다.

1) 퍼셉트론을 학습시켜 정확도를 본다(약 0.5).
2) ReLU 은닉층 1개짜리 MLP를 전체 배치 경사 하강으로 학습한다.
3) 손실 곡선과 네 점의 예측을 출력한다.
"""

import numpy as np

X = np.array([[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]])
y = np.array([0, 1, 1, 0])


def perceptron(X, y, epochs=100, lr=0.1):
    w = np.zeros(2)
    b = 0.0
    for _ in range(epochs):
        for xi, yi in zip(X, y):
            pred = 1 if xi @ w + b > 0 else 0
            err = yi - pred
            w += lr * err * xi
            b += lr * err
    return w, b


w, b = perceptron(X, y)
pred = ((X @ w + b) > 0).astype(int)
print("=== 퍼셉트론 ===")
print("  가중치:", w, " 편향:", round(b, 3))
print("  예측:", pred, " 정답:", y)
print(f"  정확도: {(pred == y).mean():.2f}  → 직선 하나로는 XOR 을 가를 수 없습니다.\n")


def softmax(Z):
    Z = Z - Z.max(axis=1, keepdims=True)
    P = np.exp(Z)
    return P / P.sum(axis=1, keepdims=True)


def forward(params, X):
    W1, b1, W2, b2 = params
    Z1 = X @ W1 + b1
    A1 = np.maximum(0, Z1)
    Z2 = A1 @ W2 + b2
    return softmax(Z2), (X, Z1, A1)


rng = np.random.default_rng(0)
H = 8
W1 = rng.normal(0, np.sqrt(2 / 2), (2, H))
b1 = np.zeros(H)
W2 = rng.normal(0, np.sqrt(2 / H), (H, 2))
b2 = np.zeros(2)
params = [W1, b1, W2, b2]
Y = np.eye(2)[y]
losses = []

for epoch in range(3000):
    P, (Xc, Z1, A1) = forward(params, X)
    loss = -np.mean(np.log(P[np.arange(4), y] + 1e-12))
    losses.append(loss)
    dZ2 = (P - Y) / 4
    dW2 = A1.T @ dZ2
    db2 = dZ2.sum(axis=0)
    dA1 = dZ2 @ W2.T
    dZ1 = dA1 * (Z1 > 0)
    dW1 = X.T @ dZ1
    db1 = dZ1.sum(axis=0)
    for p, g in zip(params, [dW1, db1, dW2, db2]):
        p -= 0.5 * g

P, (_, Z1, A1) = forward(params, X)
pred = P.argmax(axis=1)
print("=== MLP (은닉 8, ReLU) ===")
print("  손실:", [round(float(losses[i]), 4) for i in (0, 100, 500, 1000, 2999)])
print("  은닉 활성화 (첫 점):", np.round(A1[0], 2))
print("  확률:", np.round(P, 3).tolist())
print("  예측:", pred, " 정답:", y)
print(f"  정확도: {(pred == y).mean():.2f}")
print("\n→ 은닉층이 입력을 비선형으로 변환해 XOR 을 선형 분리 가능한 공간으로 옮겼습니다.")
