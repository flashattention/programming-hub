"""실습: 양자화·가지치기·지식 증류 (TODO를 채우세요)

구현할 함수
1. quantize_symmetric(x, bits=8) -> (q, scale)
   - qmax = 2**(bits-1)-1, scale = max|x| / qmax.
   - q = clip(round(x/scale), -qmax, qmax), 정수 배열.
2. dequantize(q, scale, zero_point=0) -> float 배열
   - (q - zero_point) * scale.
3. per_channel_quantize(W, bits=8, axis=0) -> (q, scales)
   - axis 방향으로 채널마다 max|x| 를 구해 스케일을 만듭니다.
   - scales 는 keepdims=True 모양.
4. magnitude_prune(W, sparsity=0.5) -> (pruned, mask)
   - |W| 의 sparsity 분위수를 threshold 로, |W| >= threshold 인 위치만 남깁니다.
   - pruned = W * mask.
5. distillation_loss(student_logits, teacher_logits, labels, T=2.0, alpha=0.5)
   - alpha * CE(student, labels) + (1-alpha) * T^2 * KL(teacher||student).
   - KL 은 log_softmax(student/T) 와 softmax(teacher/T), reduction="batchmean".
"""

import numpy as np
import torch
import torch.nn.functional as F


def quantize_symmetric(x, bits=8):
    x = np.asarray(x, dtype=np.float32)
    qmax = 2 ** (bits - 1) - 1
    scale = float(np.abs(x).max() / qmax) if x.size else 1.0
    q = np.clip(np.round(x / scale), -qmax, qmax).astype(np.int8)
    return q, scale


def dequantize(q, scale, zero_point=0):
    return (q.astype(np.float32) - zero_point) * scale


def per_channel_quantize(W, bits=8, axis=0):
    W = np.asarray(W, dtype=np.float32)
    qmax = 2 ** (bits - 1) - 1
    scales = np.abs(W).max(axis=axis, keepdims=True) / qmax
    q = np.clip(np.round(W / scales), -qmax, qmax).astype(np.int8)
    return q, scales.astype(np.float32)


def magnitude_prune(W, sparsity=0.5):
    W = np.asarray(W)
    threshold = np.quantile(np.abs(W), sparsity)
    mask = np.abs(W) >= threshold
    return W * mask, mask


def distillation_loss(student_logits, teacher_logits, labels, T=2.0, alpha=0.5):
    ce = F.cross_entropy(student_logits, labels)
    kd = F.kl_div(
        F.log_softmax(student_logits / T, dim=-1),
        F.softmax(teacher_logits / T, dim=-1),
        reduction="batchmean",
    ) * (T ** 2)
    return alpha * ce + (1 - alpha) * kd


if __name__ == "__main__":
    x = np.array([-1.0, 0.0, 0.5, 2.0])
    q, s = quantize_symmetric(x, 8)
    print("q:", q, "scale:", s, "복원:", dequantize(q, s))

# ------------------------------------------------------------------ 자가 채점
_x = np.array([[-1.0, 0.0, 0.5, 2.0], [10.0, -10.0, 0.0, 5.0]], dtype=np.float32)
_q, _s = quantize_symmetric(_x, 8)
assert _q.dtype == np.int8, "quantize_symmetric: int8 배열을 반환하세요"
assert _q.shape == _x.shape, "quantize_symmetric: 입력과 같은 모양"
assert abs(float(_s) - 10.0 / 127) < 1e-7, "quantize_symmetric: scale = max|x| / 127"
assert _q.max() == 127 and _q.min() == -127, "quantize_symmetric: 범위가 ±127 이어야 합니다"
_xh = dequantize(_q, _s)
assert np.allclose(_xh[_x == 0], 0.0), "dequantize: 0은 0으로 복원되어야 합니다"
assert np.max(np.abs(_x - _xh)) <= float(_s) / 2 + 1e-6, "dequantize: 오차가 scale/2 를 넘으면 안 됩니다"

_q4, _s4 = quantize_symmetric(_x, 4)
assert _q4.max() == 7 and _q4.min() == -7, "quantize_symmetric: bits=4 이면 ±7"

_W = np.array([[1.0, 10.0, 2.0, 20.0],
               [0.1, 1.0, 0.2, 2.0]], dtype=np.float32)
_qt, _st = quantize_symmetric(_W)
_Wt = dequantize(_qt, _st)
_qc, _sc = per_channel_quantize(_W, 8, axis=1)
_Wc = _qc.astype(np.float32) * _sc
assert _qc.shape == _W.shape and _sc.shape == (2, 1), "per_channel_quantize: (rows, 1) 스케일"
assert np.allclose(_sc[:, 0], [20.0 / 127, 2.0 / 127]), "per_channel_quantize: 행별 최댓값 사용"
_err_t = np.linalg.norm(_W - _Wt) / np.linalg.norm(_W)
_err_c = np.linalg.norm(_W - _Wc) / np.linalg.norm(_W)
assert _err_c < _err_t, "per_channel_quantize: 채널별 스케일이 텐서별보다 오차가 작아야 합니다"

_Wp, _mask = magnitude_prune(_W, 0.5)
assert _mask.shape == _W.shape and _mask.dtype == bool, "magnitude_prune: bool 마스크"
assert np.allclose(_Wp, _W * _mask), "magnitude_prune: pruned = W * mask"
_sparsity = float((_mask == 0).mean())
assert 0.4 <= _sparsity <= 0.6, f"magnitude_prune: 희소 비율이 0.5 근처여야 합니다. 현재 {_sparsity}"
assert _mask[np.unravel_index(np.abs(_W).argmax(), _W.shape)], "magnitude_prune: 가장 큰 가중치는 남겨야 합니다"
assert np.all(_Wp[~_mask] == 0), "magnitude_prune: 마스크 밖은 0"

torch.manual_seed(0)
_student = torch.randn(6, 4, requires_grad=True)
_teacher = torch.randn(6, 4)
_labels = torch.randint(0, 4, (6,))
_ce = F.cross_entropy(_student, _labels)
_loss_same = distillation_loss(_student, _student.detach(), _labels, T=2.0, alpha=0.5)
assert torch.allclose(_loss_same, 0.5 * _ce, atol=1e-6), \
    "distillation_loss: 교사와 학생이 같으면 KL=0, alpha*CE 만 남아야 합니다"
_loss_ce = distillation_loss(_student, _teacher, _labels, T=2.0, alpha=1.0)
assert torch.allclose(_loss_ce, _ce, atol=1e-6), "distillation_loss: alpha=1 이면 CE"
_loss_kd = distillation_loss(_student, _teacher, _labels, T=2.0, alpha=0.0)
assert _loss_kd.item() >= 0, "distillation_loss: KL 항은 0 이상"
_loss_kd.backward()
assert _student.grad is not None and torch.isfinite(_student.grad).all(), \
    "distillation_loss: 학생 로짓으로 경사가 흘러야 합니다"

print("✅ 모든 테스트 통과!")
