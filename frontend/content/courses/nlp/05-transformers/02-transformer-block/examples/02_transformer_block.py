"""Pre-LN 트랜스포머 블록을 조립하고 성질을 확인합니다.

- (B, T, D) 유지
- 인과 마스크: 미래 토큰을 바꿔도 과거 출력 불변
- 잔차 항등 경로: 어텐션·FFN 출력 투영을 0으로 만들면 블록은 항등 함수
- 파라미터 수와 경사 흐름
"""

import math

import torch
import torch.nn as nn

torch.manual_seed(0)


class CausalSelfAttention(nn.Module):
    def __init__(self, d_model, n_heads):
        super().__init__()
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
        s = q @ k.transpose(-2, -1) / math.sqrt(self.d)
        if mask is not None:
            s = s.masked_fill(~mask, float("-inf"))
        w = torch.softmax(s, dim=-1)
        y = (w @ v).transpose(1, 2).contiguous().view(B, T, D)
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


B, T, D, H, F = 2, 8, 32, 4, 128
block = TransformerBlock(D, H, F)
x = torch.randn(B, T, D)
mask = torch.tril(torch.ones(T, T, dtype=torch.bool)).view(1, 1, T, T)

y = block(x, mask)
n_params = sum(p.numel() for p in block.parameters())
print("입력:", tuple(x.shape), "출력:", tuple(y.shape))
print("블록 파라미터:", n_params, "(약 12*D^2 =", 12 * D * D, ")")

x2 = x.clone()
x2[:, -1] += 10.0
y2 = block(x2, mask)
print("미래 토큰 변경 후 과거 출력 최대 변화:",
      round(float((y[:, :-1] - y2[:, :-1]).detach().abs().max()), 6))

# 경사 흐름
loss = block(x, mask).pow(2).mean()
loss.backward()
for name in ("ln1.weight", "attn.qkv.weight", "ln2.weight", "ff.fc1.weight"):
    p = dict(block.named_parameters())[name]
    print(f"  {name:16s} grad norm {float(p.grad.norm()):.5f}")

# 잔차 항등 경로 확인: 두 출력 투영을 0으로
with torch.no_grad():
    block.attn.out.weight.zero_()
    block.attn.out.bias.zero_()
    block.ff.fc2.weight.zero_()
    block.ff.fc2.bias.zero_()
print("출력 투영을 0으로 만든 뒤 블록이 항등인가:",
      torch.allclose(block(x, mask), x, atol=1e-6))
