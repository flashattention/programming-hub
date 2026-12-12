"""LoRA의 저랭크 분해를 numpy로 확인합니다.

1) 전체 가중치와 LoRA 파라미터 수
2) 병합 전후 출력이 같은지
3) 랭크에 따른 저랭크 근사 오차
"""

import numpy as np

np.set_printoptions(precision=3, suppress=True)
rng = np.random.default_rng(0)

D_OUT, D_IN = 512, 512
W = rng.normal(size=(D_OUT, D_IN)) * 0.02


def lora_params(d_out, d_in, r):
    return r * (d_in + d_out)


print("전체 가중치 파라미터:", W.size)
for r in (4, 8, 16, 64):
    p = lora_params(D_OUT, D_IN, r)
    print(f"  r={r:2d}: LoRA {p:,}개 ({p / W.size:.3%})")

r, alpha = 8, 16
A = rng.normal(size=(r, D_IN)) * 0.01
B = rng.normal(size=(D_OUT, r)) * 0.01
scale = alpha / r
delta = scale * (B @ A)

x = rng.normal(size=(4, D_IN))
base = x @ W.T
lora = base + x @ delta.T
merged = x @ (W + delta).T
print("\n병합 전후 최대 차이:", float(np.abs(lora - merged).max()))

# 저랭크 근사: 임의의 ΔW 를 SVD 로 rank-r 근사
target = rng.normal(size=(128, 128)) * 0.1
U, S, Vt = np.linalg.svd(target, full_matrices=False)
print("\n임의 행렬의 랭크별 근사 오차(상대 프로베니우스):")
for k in (1, 2, 4, 8, 16, 32):
    approx = (U[:, :k] * S[:k]) @ Vt[:k]
    err = np.linalg.norm(target - approx) / np.linalg.norm(target)
    print(f"  rank {k:2d}: {err:.4f}")

print("\nLoRA 는 ΔW 를 B@A 로 직접 학습합니다. SVD 는 주어진 행렬의 최적 저랭크 근사를 보여 줍니다.")
