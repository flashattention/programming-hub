"""문자 단위 RNN 언어 모델.

짧은 한국어 문장을 글자 단위로 학습해 다음 글자를 예측하고,
학습된 모델로 새 문장을 샘플링한다. 퍼플렉시티도 계산한다.
"""

import numpy as np

TEXT = "배송이 늦어서 환불을 요청했습니다. 상담원이 친절하게 안내했습니다. " * 3
chars = sorted(set(TEXT))
V = len(chars)
C2I = {c: i for i, c in enumerate(chars)}
I2C = {i: c for c, i in C2I.items()}
ids = [C2I[c] for c in TEXT]
T = len(ids) - 1

X = np.eye(V)[ids[:-1]]
y = np.array(ids[1:])

rng = np.random.default_rng(0)
D, H = V, 48
Wx = rng.normal(0, np.sqrt(2 / D), (D, H))
Wh = rng.normal(0, np.sqrt(1 / H), (H, H))
bh = np.zeros(H)
Wy = rng.normal(0, np.sqrt(2 / H), (H, V))
by = np.zeros(V)
params = [Wx, Wh, bh, Wy, by]


def softmax(Z):
    Z = Z - Z.max(axis=1, keepdims=True)
    P = np.exp(Z)
    return P / P.sum(axis=1, keepdims=True)


def forward(X, h0, params):
    Wx, Wh, bh, Wy, by = params
    H_all = np.zeros((len(X), len(h0)))
    h = h0.copy()
    for t in range(len(X)):
        h = np.tanh(X[t] @ Wx + h @ Wh + bh)
        H_all[t] = h
    return H_all, H_all @ Wy + by


def loss_and_grads(X, y, h0, params):
    Wx, Wh, bh, Wy, by = params
    H_all, Y = forward(X, h0, params)
    P = softmax(Y)
    n = len(y)
    loss = float(-np.mean(np.log(P[np.arange(n), y] + 1e-12)))
    dY = P.copy()
    dY[np.arange(n), y] -= 1
    dY /= n
    dWy = H_all.T @ dY
    dby = dY.sum(axis=0)
    dWx = np.zeros_like(Wx)
    dWh = np.zeros_like(Wh)
    dbh = np.zeros_like(bh)
    dh_next = np.zeros_like(h0)
    for t in reversed(range(n)):
        dh = dY[t] @ Wy.T + dh_next
        dtanh = dh * (1 - H_all[t] ** 2)
        dWx += X[t][:, None] @ dtanh[None, :]
        h_prev = H_all[t - 1] if t > 0 else h0
        dWh += h_prev[:, None] @ dtanh[None, :]
        dbh += dtanh
        dh_next = dtanh @ Wh.T
    return loss, [dWx, dWh, dbh, dWy, dby]


h0 = np.zeros(H)
losses = []
for epoch in range(400):
    loss, grads = loss_and_grads(X, y, h0, params)
    for p, g in zip(params, grads):
        p -= 0.1 * np.clip(g, -1, 1)
    losses.append(loss)
    if epoch % 100 == 0 or epoch == 399:
        print(f"  에포크 {epoch + 1:3d}: loss {loss:.4f}  PPL {np.exp(loss):5.2f}")

print(f"\n어휘 {V}개, 시퀀스 {T}글자")
print("생성:", end=" ")


def sample(prompt, n=60, temperature=0.8, seed=1):
    rng = np.random.default_rng(seed)
    h = np.zeros(H)
    out = list(prompt)
    for ch in prompt:
        h = np.tanh(np.eye(V)[C2I[ch]] @ Wx + h @ Wh + bh)
    for _ in range(n):
        logits = h @ Wy + by
        p = softmax((logits / temperature)[None, :])[0]
        nxt = int(rng.choice(V, p=p))
        out.append(I2C[nxt])
        h = np.tanh(np.eye(V)[nxt] @ Wx + h @ Wh + bh)
    return "".join(out)


print(sample("배송"))
print("\n읽는 법: 손실이 줄면 다음 글자 예측이 좋아진 것입니다. PPL 은 후보 글자 수로 읽습니다.")
print("문자 단위 모델은 띄어쓰기와 문장 부호까지 그대로 학습합니다.")
