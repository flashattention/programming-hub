"""int8 양자화: 대칭 양자화와 그룹별 스케일의 오차 비교.

가중치를 int8로 저장하면 메모리가 1/2로 줄지만, 스케일을 어떻게 잡느냐에 따라
오차가 달라집니다. 큰 이상치(outlier)가 있으면 per-tensor 는 손해를 봅니다.
"""

import numpy as np

rng = np.random.default_rng(0)
weights = rng.normal(0, 0.02, size=64)
weights[0] = 1.5  # 큰 이상치


def quantize_per_tensor(x, bits=8):
    qmax = 2 ** (bits - 1) - 1
    scale = float(np.max(np.abs(x))) / qmax
    q = np.clip(np.round(x / scale), -qmax, qmax).astype(np.int8)
    return q, scale


def dequantize(q, scale):
    return q.astype(np.float32) * scale


def quantize_per_group(x, group_size=8, bits=8):
    qmax = 2 ** (bits - 1) - 1
    flat = x.reshape(-1)
    q = np.zeros_like(flat, dtype=np.int8)
    scales = []
    for start in range(0, len(flat), group_size):
        group = flat[start : start + group_size]
        scale = float(np.max(np.abs(group))) / qmax
        scales.append(scale)
        q[start : start + len(group)] = np.clip(np.round(group / scale), -qmax, qmax)
    return q, np.array(scales, dtype=np.float32)


def dequantize_per_group(q, scales, group_size=8):
    flat = q.astype(np.float32).copy()
    for i, start in enumerate(range(0, len(flat), group_size)):
        flat[start : start + group_size] *= scales[i]
    return flat


q1, s1 = quantize_per_tensor(weights)
w1 = dequantize(q1, s1)
q2, s2 = quantize_per_group(weights, group_size=8)
w2 = dequantize_per_group(q2, s2, group_size=8)

print("원본 크기:", weights.nbytes, "bytes | int8:", q1.nbytes, "bytes")
print("per-tensor scale:", round(s1, 6))
print("per-tensor MAE:", round(float(np.mean(np.abs(weights - w1))), 6))
print("per-group  MAE:", round(float(np.mean(np.abs(weights - w2))), 6))
print("원본 최대 절대값:", round(float(np.max(np.abs(weights))), 4))
print()
print("이상치 주변 값 비교")
for i in range(4):
    print(f"  w={weights[i]:+.5f}  per-tensor={w1[i]:+.5f}  per-group={w2[i]:+.5f}")
print()
print("관찰:")
print("- 이상치 하나가 per-tensor 스케일을 키워 작은 값들의 해상도를 잃게 합니다.")
print("- per-group 은 그룹마다 스케일을 잡아 작은 값도 보존합니다.")
print("- 4bit로 내려가면 오차가 커지므로, 보정 데이터로 품질을 평가해야 합니다.")
print("- GGUF·GPTQ·AWQ 같은 형식은 이 아이디어를 가중치·활성값에 확장합니다.")
