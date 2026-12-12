"""실습: 2층 MLP와 역전파 직접 구현하기

1. relu(x) -> np.maximum(0, x)
2. softmax(Z) -> 행별 확률. 행별 최댓값을 빼고 exp 한 뒤 합으로 나눕니다.
3. init_params(n_in, n_hidden, n_out, seed=0) -> [W1, b1, W2, b2]
   - W1: He 초기화 rng.normal(0, sqrt(2/n_in), (n_in, n_hidden))
   - W2: rng.normal(0, sqrt(2/n_hidden), (n_hidden, n_out))
   - b1, b2 는 0
4. cross_entropy(P, y) -> float
   - -mean(log(P[i, y[i]]))
5. forward(params, X) -> (P, cache)
   - Z1 = XW1+b1, A1 = relu(Z1), Z2 = A1W2+b2, P = softmax(Z2)
   - cache = (X, Z1, A1) 를 반환해 backward 에서 사용합니다.
6. backward(params, cache, y) -> [dW1, db1, dW2, db2]
   - Y = np.eye(C)[y]
   - dZ2 = (P - Y) / N
   - dW2 = A1.T dZ2, db2 = sum(dZ2, axis=0)
   - dA1 = dZ2 W2.T, dZ1 = dA1 * (Z1 > 0)
   - dW1 = X.T dZ1, db1 = sum(dZ1, axis=0)
7. train_mlp(X, y, n_hidden=16, epochs=500, lr=0.3, seed=0) -> (params, losses)
   - 전체 배치 경사 하강. 에포크마다 cross_entropy 를 losses 에 기록합니다.
"""

import numpy as np


def relu(x):
    return np.maximum(0.0, np.asarray(x, dtype=float))


def softmax(Z):
    Z = np.asarray(Z, dtype=float)
    Z = Z - Z.max(axis=1, keepdims=True)
    e = np.exp(Z)
    return e / e.sum(axis=1, keepdims=True)


def init_params(n_in, n_hidden, n_out, seed=0):
    rng = np.random.default_rng(seed)
    W1 = rng.normal(0, np.sqrt(2 / n_in), (n_in, n_hidden))
    W2 = rng.normal(0, np.sqrt(2 / n_hidden), (n_hidden, n_out))
    return [W1, np.zeros(n_hidden), W2, np.zeros(n_out)]


def cross_entropy(P, y):
    P = np.asarray(P, dtype=float)
    y = np.asarray(y, dtype=int)
    return float(-np.mean(np.log(P[np.arange(len(y)), y] + 1e-12)))


def forward(params, X):
    W1, b1, W2, b2 = params
    X = np.asarray(X, dtype=float)
    Z1 = X @ W1 + b1
    A1 = relu(Z1)
    Z2 = A1 @ W2 + b2
    return softmax(Z2), (X, Z1, A1)


def backward(params, cache, y):
    W1, b1, W2, b2 = params
    X, Z1, A1 = cache
    y = np.asarray(y, dtype=int)
    P, _ = forward(params, X)
    N = len(X)
    Y = np.eye(W2.shape[1])[y]
    dZ2 = (P - Y) / N
    dW2 = A1.T @ dZ2
    db2 = dZ2.sum(axis=0)
    dA1 = dZ2 @ W2.T
    dZ1 = dA1 * (Z1 > 0)
    dW1 = X.T @ dZ1
    db1 = dZ1.sum(axis=0)
    return [dW1, db1, dW2, db2]


def train_mlp(X, y, n_hidden=16, epochs=500, lr=0.3, seed=0):
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    params = init_params(X.shape[1], n_hidden, int(y.max()) + 1, seed=seed)
    losses = []
    for _ in range(epochs):
        P, cache = forward(params, X)
        losses.append(cross_entropy(P, y))
        grads = backward(params, cache, y)
        for p, g in zip(params, grads):
            p -= lr * g
    return params, losses


if __name__ == "__main__":
    X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
    y = np.array([0, 1, 1, 0])
    params, losses = train_mlp(X, y, n_hidden=8, epochs=1000, lr=0.5)
    P, _ = forward(params, X)
    print("loss:", losses[0], "→", losses[-1])
    print("predict:", P.argmax(axis=1), "gold:", y)

# ------------------------------------------------------------------ 자가 채점
assert np.allclose(relu(np.array([-2.0, 0.0, 3.0])), [0.0, 0.0, 3.0]), "relu: 음수는 0, 양수는 그대로"
_Z = np.array([[1000.0, 1000.0], [1.0, 2.0]])
_S = softmax(_Z)
assert np.allclose(_S.sum(axis=1), 1.0) and np.all(np.isfinite(_S)), "softmax: 행 합이 1 이고 overflow 가 없어야 합니다"
assert np.allclose(_S[0], [0.5, 0.5]), "softmax: 같은 점수는 같은 확률"
assert np.allclose(softmax(np.array([[1.0, 2.0, 3.0]])), np.exp([1.0, 2.0, 3.0]) / np.exp([1.0, 2.0, 3.0]).sum()), "softmax: 일반적인 경우의 값을 확인하세요"

_p = init_params(4, 6, 3, seed=0)
assert [x.shape for x in _p] == [(4, 6), (6,), (6, 3), (3,)], "init_params: 모양 (D,H), (H,), (H,C), (C,)"
assert not np.allclose(_p[0], 0) and np.allclose(_p[1], 0), "init_params: W 는 난수, b 는 0"
assert np.isclose(_p[0].std(), np.sqrt(2 / 4), rtol=0.5), "init_params: W1 의 표준편차는 sqrt(2/D) 근처(He)"

_P = np.array([[0.7, 0.2, 0.1], [0.1, 0.8, 0.1]])
assert np.isclose(cross_entropy(_P, [0, 1]), -(np.log(0.7) + np.log(0.8)) / 2), "cross_entropy: 정답 클래스 로그 확률의 평균을 음수로"

rng = np.random.default_rng(3)
_X = rng.normal(size=(5, 4))
_y = rng.integers(3, size=5)
_params = init_params(4, 6, 3, seed=1)
_P, _cache = forward(_params, _X)
assert _P.shape == (5, 3) and np.allclose(_P.sum(axis=1), 1.0), "forward: (N,C) 확률, 행 합 1"
_grads = backward(_params, _cache, _y)
assert [g.shape for g in _grads] == [x.shape for x in _params], "backward: 각 경사의 모양은 파라미터와 같아야 합니다"


def _numeric(params, X, y, eps=1e-5):
    out = []
    for p in params:
        g = np.zeros_like(p)
        it = np.nditer(p, flags=["multi_index"])
        while not it.finished:
            idx = it.multi_index
            old = p[idx]
            p[idx] = old + eps
            lp = cross_entropy(forward(params, X)[0], y)
            p[idx] = old - eps
            lm = cross_entropy(forward(params, X)[0], y)
            p[idx] = old
            g[idx] = (lp - lm) / (2 * eps)
            it.iternext()
        out.append(g)
    return out


_num = _numeric(_params, _X, _y)
for name, a, n in zip(["W1", "b1", "W2", "b2"], _grads, _num):
    rel = np.linalg.norm(a - n) / (np.linalg.norm(a) + np.linalg.norm(n) + 1e-12)
    assert rel < 1e-6, f"backward: {name} 의 해석적 경사가 수치 미분과 다릅니다(상대 오차 {rel:.2e}). 모양과 ReLU 미분을 확인하세요"

_XOR_X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
_XOR_y = np.array([0, 1, 1, 0])
_params, _losses = train_mlp(_XOR_X, _XOR_y, n_hidden=8, epochs=1500, lr=0.5, seed=0)
_P, _ = forward(_params, _XOR_X)
assert _losses[0] > _losses[-1] * 10, f"train_mlp: 손실이 충분히 줄지 않았습니다({_losses[0]:.3f} → {_losses[-1]:.3f})"
assert float((_P.argmax(axis=1) == _XOR_y).mean()) == 1.0, f"train_mlp: XOR 을 모두 맞혀야 합니다. 예측 {_P.argmax(axis=1)}"

_rng = np.random.default_rng(7)
_N = 120
_TX = np.zeros((_N, 8))
_Ty = np.zeros(_N, dtype=int)
for _i in range(_N):
    _kw = _rng.choice(8, size=3, replace=False)
    _TX[_i, _kw] = 1.0
    _Ty[_i] = int((0 in _kw) ^ (1 in _kw))      # 두 특성의 XOR
_params, _losses = train_mlp(_TX, _Ty, n_hidden=12, epochs=600, lr=0.3, seed=0)
_acc = float((forward(_params, _TX)[0].argmax(axis=1) == _Ty).mean())
assert _acc > 0.95, f"train_mlp: XOR 텍스트 패턴을 95% 이상 맞혀야 합니다. 현재 {_acc:.2f}"
_p2, _l2 = train_mlp(_TX, _Ty, n_hidden=12, epochs=5, seed=0)
_p3, _l3 = train_mlp(_TX, _Ty, n_hidden=12, epochs=5, seed=0)
assert all(np.allclose(a, b) for a, b in zip(_p2, _p3)) and np.allclose(_l2, _l3), "train_mlp: 같은 seed 면 결과가 재현되어야 합니다"
print("✅ 모든 테스트 통과!")
