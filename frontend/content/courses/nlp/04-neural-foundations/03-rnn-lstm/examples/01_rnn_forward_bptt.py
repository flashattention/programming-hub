"""RNN 순전파·BPTT와 기울기 소실.

1) 작은 시퀀스에서 해석적 BPTT 경사를 수치 미분과 비교한다.
2) 마지막 시점 손실만 역전파하며, 과거로 갈수록 기울기 노름이 줄어드는지 측정한다.
"""

import numpy as np

rng = np.random.default_rng(0)


def softmax(Z):
    Z = Z - Z.max(axis=1, keepdims=True)
    P = np.exp(Z)
    return P / P.sum(axis=1, keepdims=True)


def rnn_forward(X, h0, params):
    Wx, Wh, bh, Wy, by = params
    T, H = len(X), len(h0)
    H_all = np.zeros((T, H))
    h = h0.copy()
    for t in range(T):
        h = np.tanh(X[t] @ Wx + h @ Wh + bh)
        H_all[t] = h
    Y = H_all @ Wy + by
    return H_all, Y, (X, h0, H_all)


def sequence_loss(Y, targets):
    P = softmax(Y)
    T = len(targets)
    loss = -np.mean(np.log(P[np.arange(T), targets] + 1e-12))
    dY = P.copy()
    dY[np.arange(T), targets] -= 1
    return float(loss), dY / T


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
        dtanh = dh * (1 - H_all[t] ** 2)
        dWx += X[t][:, None] @ dtanh[None, :]
        h_prev = H_all[t - 1] if t > 0 else h0
        dWh += h_prev[:, None] @ dtanh[None, :]
        dbh += dtanh
        dh_next = dtanh @ Wh.T
    return [dWx, dWh, dbh, dWy, dby], dh_next


D, H, C, T = 4, 5, 3, 6
X = rng.normal(size=(T, D))
targets = rng.integers(C, size=T)
params = [
    rng.normal(0, 0.4, (D, H)), rng.normal(0, 0.3, (H, H)), np.zeros(H),
    rng.normal(0, 0.4, (H, C)), np.zeros(C),
]
h0 = np.zeros(H)


def loss_of(params):
    _, Y, _ = rnn_forward(X, h0, params)
    return sequence_loss(Y, targets)[0]


_, Y, cache = rnn_forward(X, h0, params)
_, dY = sequence_loss(Y, targets)
grads, _ = rnn_backward(dY, cache, params)

print("=== BPTT 수치 미분 검증 ===")
for name, p, g in zip(["Wx", "Wh", "bh", "Wy", "by"], params, grads):
    num = np.zeros_like(p)
    eps = 1e-5
    it = np.nditer(p, flags=["multi_index"])
    while not it.finished:
        idx = it.multi_index
        old = p[idx]
        p[idx] = old + eps
        lp = loss_of(params)
        p[idx] = old - eps
        lm = loss_of(params)
        p[idx] = old
        num[idx] = (lp - lm) / (2 * eps)
        it.iternext()
    rel = np.linalg.norm(g - num) / (np.linalg.norm(g) + np.linalg.norm(num) + 1e-12)
    print(f"  {name}: 상대 오차 {rel:.2e}")

print("\n=== 긴 시퀀스에서 기울기 소실 ===")
T_long = 60
X_long = rng.normal(size=(T_long, D))
h0_long = np.zeros(H)
H_long, Y_long, cache_long = rnn_forward(X_long, h0_long, params)
target_last = np.array([0])
dY_long = np.zeros((T_long, C))
P_last = softmax(Y_long[-1:])
dY_long[-1] = (P_last - np.eye(C)[target_last])[0]
_, dh = rnn_backward(dY_long, cache_long, params)

# dh 는 마지막 시점에서 h_{T-2} 로 가는 기울기. 각 시점의 dh 노름을 따로 계산한다.
dh_next = np.zeros(H)
norms = []
for t in reversed(range(T_long)):
    dh_t = dY_long[t] @ params[3].T + dh_next
    dtanh = dh_t * (1 - H_long[t] ** 2)
    norms.append((T_long - t, float(np.linalg.norm(dtanh))))
    dh_next = dtanh @ params[1].T
norms = dict(norms)
for dist in [1, 5, 10, 20, 40, 59]:
    print(f"  마지막에서 {dist:2d}칸 전: {norms[dist]:.3e}")

print("\n→ W_h 와 tanh 미분이 반복 곱해져 기울기가 지수적으로 작아집니다.")
print("→ 이것이 RNN 이 먼 과거를 학습하기 어려운 이유이고, LSTM 게이트가 필요한 이유입니다.")
