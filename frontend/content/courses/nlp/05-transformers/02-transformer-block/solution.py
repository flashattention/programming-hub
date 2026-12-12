"""실습: 위치 인코딩과 트랜스포머 블록 (TODO를 채우세요)

구현할 것
1. sinusoidal_encoding(seq_len, d_model) -> (seq_len, d_model)
   - 짝수 차원 sin(pos / 10000^(2k/d)), 홀수 차원 cos(...).
2. layer_norm(x, gamma, beta, eps=1e-5) -> 같은 모양
   - 마지막 축(특징 차원)에서 평균·분산을 계산하고 gamma, beta 를 적용합니다.
3. rms_norm(x, gamma, eps=1e-6) -> 같은 모양
   - 평균을 빼지 않고 제곱평균제곱근으로 나눈 뒤 gamma 를 곱합니다.
4. TransformerBlock.forward(x, mask=None) -> (B, T, D)
   - Pre-LN: x = x + attn(ln1(x), mask); x = x + ff(ln2(x)).
"""

import math

import numpy as np
import torch
import torch.nn as nn


def sinusoidal_encoding(seq_len, d_model):
    pos = np.arange(seq_len)[:, None]
    i = np.arange(0, d_model, 2)[None, :]
    div = np.exp(-np.log(10000.0) * i / d_model)
    pe = np.zeros((seq_len, d_model))
    pe[:, 0::2] = np.sin(pos * div)
    pe[:, 1::2] = np.cos(pos * div)
    return pe


def layer_norm(x, gamma, beta, eps=1e-5):
    x = np.asarray(x, dtype=float)
    mu = x.mean(axis=-1, keepdims=True)
    var = x.var(axis=-1, keepdims=True)
    return (x - mu) / np.sqrt(var + eps) * gamma + beta


def rms_norm(x, gamma, eps=1e-6):
    x = np.asarray(x, dtype=float)
    rms = np.sqrt((x ** 2).mean(axis=-1, keepdims=True) + eps)
    return x / rms * gamma


class CausalSelfAttention(nn.Module):
    def __init__(self, d_model, n_heads):
        super().__init__()
        assert d_model % n_heads == 0
        self.h = n_heads
        self.d = d_model // n_heads
        self.qkv = nn.Linear(d_model, 3 * d_model)
        self.out = nn.Linear(d_model, d_model)

    def forward(self, x, mask=None):
        B, T, D = x.shape
        q, k, v = self.qkv(x).chunk(3, dim=-1)
        q = q.view(B, T, self.h, self.d).transpose(1, 2)
        k = k.view(B, T, self.h, self.d).transpose(1, 2)
        v = v.view(B, T, self.h, self.d).transpose(1, 2)
        scores = q @ k.transpose(-2, -1) / math.sqrt(self.d)
        if mask is not None:
            scores = scores.masked_fill(~mask, float("-inf"))
        weights = torch.softmax(scores, dim=-1)
        y = (weights @ v).transpose(1, 2).contiguous().view(B, T, D)
        return self.out(y)


class FeedForward(nn.Module):
    def __init__(self, d_model, d_ff):
        super().__init__()
        self.fc1 = nn.Linear(d_model, d_ff)
        self.fc2 = nn.Linear(d_ff, d_model)

    def forward(self, x):
        return self.fc2(torch.nn.functional.gelu(self.fc1(x)))


class TransformerBlock(nn.Module):
    def __init__(self, d_model, n_heads, d_ff):
        super().__init__()
        self.ln1 = nn.LayerNorm(d_model)
        self.attn = CausalSelfAttention(d_model, n_heads)
        self.ln2 = nn.LayerNorm(d_model)
        self.ff = FeedForward(d_model, d_ff)

    def forward(self, x, mask=None):
        x = x + self.attn(self.ln1(x), mask)
        x = x + self.ff(self.ln2(x))
        return x


if __name__ == "__main__":
    print(sinusoidal_encoding(4, 8).round(3))
    print(layer_norm(np.array([[1.0, 2.0, 3.0]]), np.ones(3), np.zeros(3)))

# ------------------------------------------------------------------ 자가 채점
_pe = sinusoidal_encoding(10, 8)
assert isinstance(_pe, np.ndarray) and _pe.shape == (10, 8), "sinusoidal_encoding: (seq_len, d_model) 배열"
assert np.isclose(_pe[0, 0], 0.0) and np.isclose(_pe[0, 1], 1.0), "sinusoidal_encoding: 위치 0은 sin=0, cos=1"
assert np.isclose(_pe[1, 0], np.sin(1.0)) and np.isclose(_pe[1, 1], np.cos(1.0)), \
    "sinusoidal_encoding: 위치 1의 sin/cos 값을 확인하세요"
assert np.allclose(_pe[0, 0::2], 0.0) and np.allclose(_pe[0, 1::2], 1.0), \
    "sinusoidal_encoding: 짝수 차원 sin, 홀수 차원 cos"
_dots = [float(_pe[p] @ _pe[p + 3]) for p in range(7)]
assert np.std(_dots) < 1e-9, "sinusoidal_encoding: 내적이 상대 위치 k 에만 의존해야 합니다"
assert len({tuple(np.round(r, 6)) for r in _pe}) == 10, "sinusoidal_encoding: 위치마다 다른 벡터여야 합니다"

_x = np.array([[1.0, 2.0, 3.0], [5.0, 5.0, 5.0]])
_ln = layer_norm(_x, np.ones(3), np.zeros(3))
assert _ln.shape == _x.shape, "layer_norm: 입력과 같은 모양"
assert np.allclose(_ln[0].mean(), 0.0, atol=1e-6), "layer_norm: 각 행의 평균이 0이어야 합니다"
assert np.allclose(_ln[0].var(), 1.0, atol=1e-4), "layer_norm: 각 행의 분산이 1이어야 합니다"
assert np.all(np.isfinite(_ln)), "layer_norm: 상수 행에서도 유한해야 합니다(eps)"
_aff = layer_norm(_x, np.array([2.0, 3.0, 4.0]), np.array([1.0, -1.0, 0.0]))
assert np.allclose(_aff[0], _ln[0] * [2, 3, 4] + [1, -1, 0]), "layer_norm: gamma, beta 를 적용하세요"

_r = rms_norm(np.array([[3.0, 4.0]]), np.array([1.0, 1.0]))
assert np.allclose(_r, [[3.0, 4.0]] / np.sqrt(12.5)), "rms_norm: 제곱평균제곱근으로 나누세요"
assert np.allclose(rms_norm(np.array([[1.0, 1.0]]), np.ones(2)), [[1.0, 1.0]]), \
    "rms_norm: 평균을 빼지 않습니다(중심화 없음)"
assert np.allclose(rms_norm(np.array([[3.0, 4.0]]), np.array([2.0, 0.5])),
                   [[3.0, 4.0]] / np.sqrt(12.5) * [2.0, 0.5]), "rms_norm: gamma 를 곱하세요"

torch.manual_seed(0)
_block = TransformerBlock(16, 2, 32)
_xb = torch.randn(2, 6, 16)
_mask = torch.tril(torch.ones(6, 6, dtype=torch.bool)).view(1, 1, 6, 6)
_yb = _block(_xb, _mask)
assert tuple(_yb.shape) == (2, 6, 16), f"블록 출력은 (B, T, D) 입니다. 현재 {tuple(_yb.shape)}"
_manual = _xb + _block.attn(_block.ln1(_xb), _mask)
_manual = _manual + _block.ff(_block.ln2(_manual))
assert torch.allclose(_yb, _manual, atol=1e-6), \
    "forward: x = x + attn(ln1(x)); x = x + ff(ln2(x)) 순서인지 확인하세요"

_xb2 = _xb.clone()
_xb2[:, -1] += 10.0
_yb2 = _block(_xb2, _mask)
assert torch.allclose(_yb[:, :-1], _yb2[:, :-1], atol=1e-6), \
    "forward: 인과 마스크를 어텐션에 전달해 미래 정보를 막아야 합니다"

_y_nomask = _block(_xb)
assert tuple(_y_nomask.shape) == (2, 6, 16), "forward: mask 가 None 이어도 동작해야 합니다"

import copy
_id_block = copy.deepcopy(_block)
with torch.no_grad():
    _id_block.attn.out.weight.zero_()
    _id_block.attn.out.bias.zero_()
    _id_block.ff.fc2.weight.zero_()
    _id_block.ff.fc2.bias.zero_()
assert torch.allclose(_id_block(_xb, _mask), _xb, atol=1e-6), \
    "forward: 잔차 연결이 있으면 출력 투영이 0일 때 블록이 항등이어야 합니다"

_loss = _block(_xb, _mask).pow(2).mean()
_loss.backward()
assert _block.attn.qkv.weight.grad is not None, "forward: 어텐션까지 경사가 흘러야 합니다"
assert float(_block.attn.qkv.weight.grad.abs().sum()) > 0, "forward: 어텐션 경사가 0이면 안 됩니다"

_perm = torch.tensor([2, 0, 5, 1, 4, 3])
_yp = _block(_xb[:, _perm], None)
assert torch.allclose(_yp, _block(_xb, None)[:, _perm], atol=1e-6), \
    "forward: 위치 인코딩이 없는 블록은 토큰 순서를 바꾸면 출력도 같은 순서로 바뀝니다"

print("✅ 모든 테스트 통과!")
