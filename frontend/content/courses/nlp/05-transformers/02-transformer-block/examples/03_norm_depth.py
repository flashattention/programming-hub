"""Pre-LN과 Post-LN을 같은 깊이로 쌓아 활성화·기울기 통계를 비교합니다.

작은 모델이므로 절대적 우열을 주장하는 실험이 아니라,
층을 지날 때 값의 분포가 어떻게 달라지는지 관찰하는 용도입니다.
"""

import math

import torch
import torch.nn as nn

torch.manual_seed(0)


class Attn(nn.Module):
    def __init__(self, d, h):
        super().__init__()
        self.h, self.d = h, d // h
        self.qkv = nn.Linear(d, 3 * d)
        self.out = nn.Linear(d, d)

    def forward(self, x):
        B, T, D = x.shape
        q, k, v = self.qkv(x).chunk(3, -1)
        q = q.view(B, T, self.h, self.d).transpose(1, 2)
        k = k.view(B, T, self.h, self.d).transpose(1, 2)
        v = v.view(B, T, self.h, self.d).transpose(1, 2)
        w = torch.softmax(q @ k.transpose(-2, -1) / math.sqrt(self.d), -1)
        return self.out((w @ v).transpose(1, 2).contiguous().view(B, T, D))


class FF(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d))

    def forward(self, x):
        return self.net(x)


class Block(nn.Module):
    def __init__(self, d, h, pre_ln):
        super().__init__()
        self.pre = pre_ln
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.attn, self.ff = Attn(d, h), FF(d)

    def forward(self, x):
        if self.pre:
            x = x + self.attn(self.ln1(x))
            x = x + self.ff(self.ln2(x))
        else:
            x = self.ln1(x + self.attn(x))
            x = self.ln2(x + self.ff(x))
        return x


def run(pre_ln, depth=8, d=32, h=4, T=16, B=4):
    torch.manual_seed(1)
    blocks = nn.ModuleList([Block(d, h, pre_ln) for _ in range(depth)])
    x = torch.randn(B, T, d)
    stats = []
    for blk in blocks:
        x = blk(x)
        stats.append((float(x.detach().mean()), float(x.detach().std())))
    loss = x.pow(2).mean()
    loss.backward()
    grads = [float(blk.attn.qkv.weight.grad.norm()) for blk in blocks]
    return stats, grads


for pre in (True, False):
    stats, grads = run(pre)
    name = "Pre-LN " if pre else "Post-LN"
    print(f"=== {name} ===")
    for i, (m, s) in enumerate(stats, 1):
        if i in (1, 2, 4, 8):
            print(f"  층 {i}: 평균 {m: .4f}  표준편차 {s:.4f}")
    print(f"  qkv 경사 노름: 1층 {grads[0]:.3e} / 8층 {grads[-1]:.3e}")
