"""역전파 검증: 해석적 경사 vs 수치 미분.

중심 차분으로 각 파라미터의 손실 변화를 재고, backward() 가 계산한 값과 비교한다.
ReLU 미분을 일부러 틀리게 구현하면 상대 오차가 커지는 것도 확인한다.
"""

import numpy as np

rng = np.random.default_rng(0)
N, D, H, C = 6, 4, 5, 3
X = rng.normal(size=(N, D))
y = rng.integers(C, size=N)
Y = np.eye(C)[y]
params = [
    rng.normal(0, 0.5, (D, H)), np.zeros(H),
    rng.normal(0, 0.5, (H, C)), np.zeros(C),
]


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


def loss(params):
    P, _ = forward(params, X)
    return -np.mean(np.log(P[np.arange(N), y] + 1e-12))


def backward(params, cache, relu_grad_correct=True):
    W1, b1, W2, b2 = params
    Xc, Z1, A1 = cache
    P, _ = forward(params, Xc)
    dZ2 = (P - Y) / N
    dW2 = A1.T @ dZ2
    db2 = dZ2.sum(axis=0)
    dA1 = dZ2 @ W2.T
    dZ1 = dA1 * ((Z1 > 0) if relu_grad_correct else np.ones_like(Z1))
    dW1 = Xc.T @ dZ1
    db1 = dZ1.sum(axis=0)
    return [dW1, db1, dW2, db2]


def numeric_grad(params, eps=1e-5):
    grads = []
    for p in params:
        g = np.zeros_like(p)
        it = np.nditer(p, flags=["multi_index"])
        while not it.finished:
            idx = it.multi_index
            old = p[idx]
            p[idx] = old + eps
            lp = loss(params)
            p[idx] = old - eps
            lm = loss(params)
            p[idx] = old
            g[idx] = (lp - lm) / (2 * eps)
            it.iternext()
        grads.append(g)
    return grads


def relative_error(a, b):
    return float(np.linalg.norm(a - b) / (np.linalg.norm(a) + np.linalg.norm(b) + 1e-12))


P, cache = forward(params, X)
analytic = backward(params, cache)
numeric = numeric_grad(params)
print("=== 해석적 경사 vs 수치 미분 ===")
for name, a, n in zip(["W1", "b1", "W2", "b2"], analytic, numeric):
    print(f"  {name}: 상대 오차 {relative_error(a, n):.2e}")

print("\n=== ReLU 미분을 틀리게 했을 때 ===")
bad = backward(params, cache, relu_grad_correct=False)
for name, a, n in zip(["W1", "b1", "W2", "b2"], bad, numeric):
    print(f"  {name}: 상대 오차 {relative_error(a, n):.2e}")

print("\n읽는 법: 올바른 구현은 상대 오차가 1e-6 근처입니다.")
print("ReLU 미분을 1로 두면 W1, b1 의 경사가 크게 어긋납니다. 손실이 이상하면 먼저 경사를 검증하세요.")
