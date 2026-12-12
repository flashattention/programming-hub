"""PyTorch 멀티 헤드 어텐션 모듈과 마스크 검증.

- (B, T, D) → (B, h, T, d) → 결합
- 인과 마스크: 미래 토큰을 바꿔도 과거 출력이 변하지 않아야 함
- 역전파로 모든 투영 행렬에 경사가 흐르는지 확인
"""

import math

import torch
import torch.nn as nn

torch.manual_seed(0)


class MultiHeadAttention(nn.Module):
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
        w = torch.softmax(scores, dim=-1)
        y = (w @ v).transpose(1, 2).contiguous().view(B, T, D)
        return self.out(y), w


B, T, D, H = 2, 6, 16, 4
mha = MultiHeadAttention(D, H)
x = torch.randn(B, T, D)
causal = torch.tril(torch.ones(T, T, dtype=torch.bool)).view(1, 1, T, T)

y, w = mha(x, causal)
print("입력:", tuple(x.shape), "출력:", tuple(y.shape), "가중치:", tuple(w.shape))
print("가중치 행 합(1이어야 함):", w.sum(-1)[0, 0].tolist())
print("미래 위치 가중치 최대값:", float(w[0, :, torch.triu(torch.ones(T, T), 1) == 1].max()))

# 미래 토큰을 바꿔도 과거 출력은 그대로
x2 = x.clone()
x2[:, -1, :] += 5.0
y2, _ = mha(x2, causal)
print("마지막 토큰 변경 후 앞 5개 출력의 최대 변화:",
      round(float((y[:, :-1] - y2[:, :-1]).abs().max()), 6))

# 역전파
loss = y.pow(2).mean()
loss.backward()
for name, p in mha.named_parameters():
    print(f"  {name:12s} grad 존재: {p.grad is not None}, 노름: {float(p.grad.norm()):.4f}")
