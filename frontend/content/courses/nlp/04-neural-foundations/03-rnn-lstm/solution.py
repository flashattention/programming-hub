"""실습: RNN·BPTT·LSTM 직접 구현하기

1. sigmoid(x)
2. rnn_forward(X, h0, params) -> (H_all, Y, cache)
   - params = [Wx(D,H), Wh(H,H), bh(H,), Wy(H,C), by(C,)]
   - h_t = tanh(x_t Wx + h_{t-1} Wh + bh), Y = H_all Wy + by
   - cache = (X, h0, H_all)
3. sequence_loss(Y, targets) -> (loss, dY)
   - 소프트맥스 교차 엔트로피의 시점 평균.
   - dY = (P - onehot) / T
4. rnn_backward(dY, cache, params) -> (grads, dh0)
   - grads = [dWx, dWh, dbh, dWy, dby]
   - 시간 역순으로 dh = dY[t] Wyᵀ + dh_next,
     dtanh = dh * (1 - h_t²), 누적 후 dh_next = dtanh Whᵀ
5. train_rnn(X, y, hidden=16, epochs=300, lr=0.1, seed=0) -> (params, losses)
   - V = X.shape[1], C = V. Wx,Wh,Wy 는 작은 난수, b 는 0.
   - 전체 시퀀스를 한 번에 학습하고, 기울기 노름을 5로 자릅니다.
6. lstm_forward(X, h0, c0, params) -> (H_all, C_all, cache)
   - params = [Wx(D,4H), Wh(H,4H), b(4H,)]
   - 게이트 순서는 forget, input, candidate, output.
   - f=σ, i=σ, g=tanh, o=σ, c=f⊙c_prev+i⊙g, h=o⊙tanh(c)
"""

import numpy as np


def sigmoid(x):
    x = np.asarray(x, dtype=float)
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))


def rnn_forward(X, h0, params):
    Wx, Wh, bh, Wy, by = params
    X = np.asarray(X, dtype=float)
    T, H = len(X), len(h0)
    H_all = np.zeros((T, H))
    h = h0.copy()
    for t in range(T):
        h = np.tanh(X[t] @ Wx + h @ Wh + bh)
        H_all[t] = h
    Y = H_all @ Wy + by
    return H_all, Y, (X, h0, H_all)


def sequence_loss(Y, targets):
    Y = np.asarray(Y, dtype=float)
    targets = np.asarray(targets, dtype=int)
    Z = Y - Y.max(axis=1, keepdims=True)
    P = np.exp(Z)
    P /= P.sum(axis=1, keepdims=True)
    T = len(targets)
    loss = float(-np.mean(np.log(P[np.arange(T), targets] + 1e-12)))
    dY = P.copy()
    dY[np.arange(T), targets] -= 1.0
    return loss, dY / T


def rnn_backward(dY, cache, params):
    Wx, Wh, bh, Wy, by = params
    X, h0, H_all = cache
    T, H = H_all.shape
    dWy = H_all.T @ dY
    dby = dY.sum(axis=0)
    dWx = np.zeros_like(Wx)
    dWh = np.zeros_like(Wh)
    dbh = np.zeros_like(bh)
    dh_next = np.zeros(H)
    for t in reversed(range(T)):
        dh = dY[t] @ Wy.T + dh_next
        dtanh = dh * (1.0 - H_all[t] ** 2)
        dWx += X[t][:, None] @ dtanh[None, :]
        h_prev = H_all[t - 1] if t > 0 else h0
        dWh += h_prev[:, None] @ dtanh[None, :]
        dbh += dtanh
        dh_next = dtanh @ Wh.T
    return [dWx, dWh, dbh, dWy, dby], dh_next


def train_rnn(X, y, hidden=16, epochs=300, lr=0.1, seed=0):
    rng = np.random.default_rng(seed)
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    D = X.shape[1]
    V = D
    params = [
        rng.normal(0, np.sqrt(2 / D), (D, hidden)),
        rng.normal(0, np.sqrt(1 / hidden), (hidden, hidden)),
        np.zeros(hidden),
        rng.normal(0, np.sqrt(2 / hidden), (hidden, V)),
        np.zeros(V),
    ]
    h0 = np.zeros(hidden)
    losses = []
    for _ in range(epochs):
        _, Y, cache = rnn_forward(X, h0, params)
        loss, dY = sequence_loss(Y, y)
        grads, _ = rnn_backward(dY, cache, params)
        norm = np.sqrt(sum(float((g * g).sum()) for g in grads))
        scale = 5.0 / norm if norm > 5.0 else 1.0
        for p, g in zip(params, grads):
            p -= lr * scale * g
        losses.append(loss)
    return params, losses


def lstm_forward(X, h0, c0, params):
    Wx, Wh, b = params
    X = np.asarray(X, dtype=float)
    T, H = len(X), len(h0)
    H_all = np.zeros((T, H))
    C_all = np.zeros((T, H))
    F_all = np.zeros((T, H))
    h, c = h0.copy(), c0.copy()
    for t in range(T):
        z = X[t] @ Wx + h @ Wh + b
        f = sigmoid(z[:H])
        i = sigmoid(z[H:2 * H])
        g = np.tanh(z[2 * H:3 * H])
        o = sigmoid(z[3 * H:])
        c = f * c + i * g
        h = o * np.tanh(c)
        H_all[t], C_all[t], F_all[t] = h, c, f
    return H_all, C_all, (X, h0, c0, F_all)


if __name__ == "__main__":
    X = np.eye(4)[[0, 1, 2, 3, 0, 1, 2, 3]]
    y = np.array([1, 2, 3, 0, 1, 2, 3, 0])
    params, losses = train_rnn(X, y, hidden=16, epochs=300)
    H, Y, _ = rnn_forward(X, np.zeros(16), params)
    print("loss:", losses[0], "→", losses[-1])
    print("accuracy:", (Y.argmax(1) == y).mean())

# ------------------------------------------------------------------ 자가 채점
assert np.isclose(sigmoid(0.0), 0.5) and np.isclose(sigmoid(1000.0), 1.0), "sigmoid: 0→0.5, 큰 값→1"
assert np.allclose(sigmoid(np.array([-1.0, 0.0, 1.0])), 1 / (1 + np.exp([1.0, 0.0, -1.0]))), "sigmoid: 정의를 확인하세요"

rng = np.random.default_rng(0)
D, H, C, T = 4, 5, 3, 6
_X = rng.normal(size=(T, D))
_y = rng.integers(C, size=T)
_params = [rng.normal(0, 0.4, (D, H)), rng.normal(0, 0.3, (H, H)), np.zeros(H),
           rng.normal(0, 0.4, (H, C)), np.zeros(C)]
_h0 = np.zeros(H)
_H, _Y, _cache = rnn_forward(_X, _h0, _params)
assert _H.shape == (T, H) and _Y.shape == (T, C), "rnn_forward: H_all (T,H), Y (T,C)"
_loss, _dY = sequence_loss(_Y, _y)
assert _dY.shape == _Y.shape and np.allclose(_dY.sum(axis=1), 0.0), "sequence_loss: dY 의 각 시점 합은 0(확률-원핫)"
assert np.isclose(_loss, -np.mean(np.log(np.exp(_Y - _Y.max(1, keepdims=True)) / np.exp(_Y - _Y.max(1, keepdims=True)).sum(1, keepdims=True))[np.arange(T), _y])), "sequence_loss: 교차 엔트로피를 확인하세요"


def _loss(params):
    return sequence_loss(rnn_forward(_X, _h0, params)[1], _y)[0]


_grads, _dh0 = rnn_backward(_dY, _cache, _params)
assert [g.shape for g in _grads] == [p.shape for p in _params], "rnn_backward: 경사 모양은 파라미터와 같아야 합니다"
for name, p, g in zip(["Wx", "Wh", "bh", "Wy", "by"], _params, _grads):
    num = np.zeros_like(p)
    eps = 1e-5
    it = np.nditer(p, flags=["multi_index"])
    while not it.finished:
        idx = it.multi_index
        old = p[idx]
        p[idx] = old + eps
        lp = _loss(_params)
        p[idx] = old - eps
        lm = _loss(_params)
        p[idx] = old
        num[idx] = (lp - lm) / (2 * eps)
        it.iternext()
    rel = np.linalg.norm(g - num) / (np.linalg.norm(g) + np.linalg.norm(num) + 1e-12)
    assert rel < 1e-6, f"rnn_backward: {name} 의 상대 오차가 큽니다({rel:.2e}). 시간 역순 누적과 dh_next 를 확인하세요"
assert _dh0.shape == (H,), "rnn_backward: dh0 모양은 (H,)"

_Xc = np.eye(4)[[0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3]]
_yc = np.array([1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0])
_p, _losses = train_rnn(_Xc, _yc, hidden=16, epochs=300, lr=0.1, seed=0)
_Yc = rnn_forward(_Xc, np.zeros(16), _p)[1]
_acc = float((_Yc.argmax(1) == _yc).mean())
assert _losses[0] > _losses[-1] * 3, f"train_rnn: 손실이 충분히 줄지 않았습니다({_losses[0]:.3f} → {_losses[-1]:.3f})"
assert _acc > 0.95, f"train_rnn: 다음 토큰을 95% 이상 맞혀야 합니다. 현재 {_acc:.2f}"

_hl = 2
_Wx0 = np.zeros((1, 4 * _hl)); _Wh0 = np.zeros((_hl, 4 * _hl)); _b0 = np.zeros(4 * _hl)
_b0[_hl:2 * _hl] = -10.0; _b0[3 * _hl:] = 10.0
_x1 = np.ones((5, 1)); _h_init = np.zeros(_hl); _c_init = np.array([1.0, -1.0])

_b0[:_hl] = np.log(0.9 / 0.1)
_Hk, _Ck, _ = lstm_forward(_x1, _h_init, _c_init, [_Wx0, _Wh0, _b0])
assert _Ck.shape == (5, _hl) and _Hk.shape == (5, _hl), "lstm_forward: (T,H) 모양"
assert abs(_Ck[-1, 0] - 0.9 ** 5) < 1e-6, "lstm_forward: forget=0.9, input=0 이면 c 가 0.9씩 유지되어야 합니다"
assert abs(_Ck[-1, 1] + 0.9 ** 5) < 1e-6, "lstm_forward: 음수 셀 상태도 부호를 유지해야 합니다"
_b0[:_hl] = np.log(0.01 / 0.99)
_Hk, _Ck, _ = lstm_forward(_x1, _h_init, _c_init, [_Wx0, _Wh0, _b0])
assert abs(_Ck[-1, 0]) < 1e-6, "lstm_forward: forget≈0 이면 셀 상태가 소거되어야 합니다"

_p2, _l2 = train_rnn(_Xc, _yc, hidden=8, epochs=5, seed=2)
_p3, _l3 = train_rnn(_Xc, _yc, hidden=8, epochs=5, seed=2)
assert all(np.allclose(a, b) for a, b in zip(_p2, _p3)) and np.allclose(_l2, _l3), "train_rnn: 같은 seed 면 재현되어야 합니다"
print("✅ 모든 테스트 통과!")
