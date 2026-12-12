"""LSTM 게이트의 동작.

망각 게이트를 0.9와 0.01로 고정하고, 입력 게이트를 닫은 채
셀 상태가 유지되는지 vs 소거되는지 확인한다.
마지막에 LSTM·GRU의 파라미터 수를 계산한다.
"""

import numpy as np


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))


def lstm_step(x, h, c, p):
    Wx, Wh, b = p
    z = x @ Wx + h @ Wh + b              # (4H,)
    H = len(h)
    f = sigmoid(z[:H])
    i = sigmoid(z[H:2 * H])
    g = np.tanh(z[2 * H:3 * H])
    o = sigmoid(z[3 * H:])
    c_new = f * c + i * g
    h_new = o * np.tanh(c_new)
    return h_new, c_new, (f, i, g, o)


H, D = 2, 1
# 게이트 순서: forget, input, candidate, output
Wx = np.zeros((D, 4 * H))
Wh = np.zeros((H, 4 * H))
b = np.zeros(4 * H)


def make_params(forget_bias):
    b = np.zeros(4 * H)
    b[H:2 * H] = -10.0          # input gate 닫힘
    b[:H] = forget_bias         # forget gate: logit
    b[3 * H:] = 10.0            # output gate 열림
    return (Wx, Wh, b)


x = np.array([1.0])
h = np.zeros(H)
c = np.array([1.0, -1.0])

print("=== 망각 게이트 0.9 (유지) ===")
p = make_params(np.log(0.9 / 0.1))
for step in range(5):
    h, c, (f, i, g, o) = lstm_step(x, h, c, p)
    print(f"  step {step + 1}: f={f[0]:.3f} c={np.round(c, 3)}")

print("\n=== 망각 게이트 0.01 (소거) ===")
p = make_params(np.log(0.01 / 0.99))
h = np.zeros(H)
c = np.array([1.0, -1.0])
for step in range(5):
    h, c, (f, i, g, o) = lstm_step(x, h, c, p)
    print(f"  step {step + 1}: f={f[0]:.3f} c={np.round(c, 3)}")

print("\n=== 파라미터 수 (D=100, H=128) ===")
D2, H2 = 100, 128
lstm = 4 * (D2 * H2 + H2 * H2 + H2)
gru = 3 * (D2 * H2 + H2 * H2 + H2)
simple = D2 * H2 + H2 * H2 + H2
print(f"  단순 RNN: {simple:,}")
print(f"  GRU     : {gru:,}")
print(f"  LSTM    : {lstm:,}")
print("\n→ LSTM 은 게이트 4개, GRU 는 3개분의 파라미터를 가집니다.")
print("→ 셀 상태를 덧셈으로 갱신하는 경로가 장기 기억과 기울기 흐름을 돕습니다.")
