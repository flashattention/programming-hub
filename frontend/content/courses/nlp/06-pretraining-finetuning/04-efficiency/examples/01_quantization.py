"""양자화: 대칭·비대칭, 텐서별·채널별, 클리핑 오차를 비교합니다."""

import numpy as np

np.set_printoptions(precision=3, suppress=True)
rng = np.random.default_rng(0)

W = rng.normal(size=(64, 128)).astype(np.float32)
W[0] *= 20.0          # 한 채널의 범위가 매우 큰 경우
W[1] *= 5.0


def quantize_symmetric(x, bits=8):
    qmax = 2 ** (bits - 1) - 1
    scale = np.abs(x).max() / qmax
    q = np.clip(np.round(x / scale), -qmax, qmax).astype(np.int8)
    return q, scale


def dequantize(q, scale, zero_point=0):
    return (q.astype(np.float32) - zero_point) * scale


def quantize_per_channel(W, bits=8, axis=0):
    qmax = 2 ** (bits - 1) - 1
    scales = np.abs(W).max(axis=axis, keepdims=True) / qmax
    q = np.clip(np.round(W / scales), -qmax, qmax).astype(np.int8)
    return q, scales


def rel_error(a, b):
    return float(np.linalg.norm(a - b) / np.linalg.norm(a))


q_t, s_t = quantize_symmetric(W)
W_t = dequantize(q_t, s_t)
print("텐서별 대칭 양자화")
print("  스케일:", round(float(s_t), 5))
print("  상대 오차:", round(rel_error(W, W_t), 4))
print("  float32 대비 저장 크기:", round(W.nbytes / q_t.nbytes, 1), "배 작음")

q_c, s_c = quantize_per_channel(W)
W_c = (q_c.astype(np.float32) * s_c)
print("\n채널별 대칭 양자화")
print("  스케일 앞 3개:", s_c[:3, 0].round(5))
print("  상대 오차:", round(rel_error(W, W_c), 4))
print("  개선:", round((rel_error(W, W_t) - rel_error(W, W_c)) / rel_error(W, W_t) * 100, 1), "%")

# 비대칭 양자화 (ReLU 활성화처럼 0 이상인 분포)
x = np.abs(rng.normal(size=1000)).astype(np.float32) * 2
x[:5] = 50.0          # 이상치
qmax, qmin = 255, 0
scale = (x.max() - x.min()) / (qmax - qmin)
zp = int(round(qmin - x.min() / scale))
q = np.clip(np.round(x / scale) + zp, qmin, qmax).astype(np.uint8)
x_hat = (q.astype(np.float32) - zp) * scale
print("\n비대칭 양자화")
print("  스케일:", round(float(scale), 4), "영점:", zp)
print("  상대 오차:", round(rel_error(x, x_hat), 4))

# 이상치를 99.5 백분위로 클리핑
clip = np.quantile(x, 0.995)
xc = np.clip(x, 0, clip)
scale_c = (xc.max() - xc.min()) / (qmax - qmin)
zp_c = int(round(qmin - xc.min() / scale_c))
qc = np.clip(np.round(xc / scale_c) + zp_c, qmin, qmax).astype(np.uint8)
xc_hat = (qc.astype(np.float32) - zp_c) * scale_c
mask = x < clip
print("  비이상치 상대 오차(클리핑 전):", round(rel_error(x[mask], x_hat[mask]), 4))
print("  비이상치 상대 오차(클리핑 후):", round(rel_error(x[mask], xc_hat[mask]), 4))
print("  이상치 최대 절대 오차:", round(float(np.abs(x[~mask] - xc_hat[~mask]).max()), 3))
print("  (클리핑은 이상치 자체의 오차를 키우지만 나머지 값의 해상도를 살립니다)")
