"""위치 인코딩: 사인파, 상대 위치 성질, RoPE.

1) 사인파 인코딩의 값과 노름
2) 위치 p와 p+k의 내적이 p에 거의 무관하고 k에 의존하는지
3) RoPE 회전 후 내적이 상대 거리만 반영하는지
"""

import numpy as np

np.set_printoptions(precision=3, suppress=True)


def sinusoidal_encoding(seq_len, d_model):
    pos = np.arange(seq_len)[:, None]
    i = np.arange(0, d_model, 2)[None, :]
    div = np.exp(-np.log(10000.0) * i / d_model)
    pe = np.zeros((seq_len, d_model))
    pe[:, 0::2] = np.sin(pos * div)
    pe[:, 1::2] = np.cos(pos * div)
    return pe


T, D = 12, 16
PE = sinusoidal_encoding(T, D)
print("인코딩 모양:", PE.shape)
print("앞 4개 위치, 앞 8차원:\n", PE[:4, :8])
print("각 위치 벡터의 L2 노름(거의 일정):", np.round(np.linalg.norm(PE, axis=1), 3))
print("서로 다른 위치의 최소 거리:", round(float(
    np.min(np.linalg.norm(PE[:, None] - PE[None, :], axis=-1) + np.eye(T) * 99)), 4))

print("\n=== 상대 위치 성질 ===")
for k in (1, 3, 6):
    dots = [float(PE[p] @ PE[p + k]) for p in range(T - k)]
    print(f"k={k}: 내적 평균 {np.mean(dots):7.3f}, 표준편차 {np.std(dots):.6f}")

print("\n=== RoPE ===")
def rope(x, pos, base=10000.0):
    """x: (d,) 벡터, pos: 위치. 짝/홀을 2차원 회전."""
    d = len(x)
    theta = base ** (-np.arange(0, d, 2) / d)
    ang = pos * theta
    out = x.copy()
    out[0::2] = x[0::2] * np.cos(ang) - x[1::2] * np.sin(ang)
    out[1::2] = x[0::2] * np.sin(ang) + x[1::2] * np.cos(ang)
    return out


rng = np.random.default_rng(0)
q = rng.normal(size=D)
k = rng.normal(size=D)
print("위치 (m, n)별 회전 후 내적:")
for m in range(3):
    row = [round(float(rope(q, m) @ rope(k, n)), 4) for n in range(3)]
    print(f"  m={m}:", row)
print("→ 같은 |m-n| 이면 값이 같다:",
      np.allclose(rope(q, 2) @ rope(k, 1), rope(q, 1) @ rope(k, 0)))
print("→ 위치를 바꾸면 값이 달라진다:",
      not np.isclose(rope(q, 1) @ rope(k, 0), rope(q, 0) @ rope(k, 1)))
