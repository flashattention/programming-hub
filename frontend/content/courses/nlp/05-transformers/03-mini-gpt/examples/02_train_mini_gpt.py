"""미니 GPT 학습과 자기회귀 생성.

- 2층, 48차원, 4헤드, 문자 어휘 43개
- 240스텝 학습 (CPU 1~2초)
- 손실·퍼플렉시티 곡선과 프롬프트 생성
"""

import math
import sys
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from corpus import TEXT, build_vocab, decode, encode

torch.manual_seed(0)
chars, stoi, itos = build_vocab()
V = len(chars)
data = torch.tensor(encode(TEXT, stoi), dtype=torch.long)

D, H, L, BLOCK = 48, 4, 2, 24


class CausalSelfAttention(nn.Module):
    def __init__(self):
        super().__init__()
        self.h, self.d = H, D // H
        self.qkv = nn.Linear(D, 3 * D)
        self.out = nn.Linear(D, D)

    def forward(self, x, mask):
        B, T, _ = x.shape
        q, k, v = self.qkv(x).chunk(3, dim=-1)
        q = q.view(B, T, self.h, self.d).transpose(1, 2)
        k = k.view(B, T, self.h, self.d).transpose(1, 2)
        v = v.view(B, T, self.h, self.d).transpose(1, 2)
        s = q @ k.transpose(-2, -1) / math.sqrt(self.d)
        s = s.masked_fill(~mask, float("-inf"))
        w = torch.softmax(s, dim=-1)
        y = (w @ v).transpose(1, 2).contiguous().view(B, T, D)
        return self.out(y)


class FeedForward(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(D, 4 * D), nn.GELU(), nn.Linear(4 * D, D))

    def forward(self, x):
        return self.net(x)


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.ln1 = nn.LayerNorm(D)
        self.attn = CausalSelfAttention()
        self.ln2 = nn.LayerNorm(D)
        self.ff = FeedForward()

    def forward(self, x, mask):
        x = x + self.attn(self.ln1(x), mask)
        x = x + self.ff(self.ln2(x))
        return x


class MiniGPT(nn.Module):
    def __init__(self):
        super().__init__()
        self.tok = nn.Embedding(V, D)
        self.pos = nn.Embedding(BLOCK, D)
        self.blocks = nn.ModuleList([Block() for _ in range(L)])
        self.ln_f = nn.LayerNorm(D)
        self.head = nn.Linear(D, V, bias=False)
        self.head.weight = self.tok.weight
        self.apply(self._init)

    def _init(self, m):
        if isinstance(m, nn.Linear):
            nn.init.normal_(m.weight, std=0.02)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, std=0.02)

    def forward(self, idx):
        B, T = idx.shape
        x = self.tok(idx) + self.pos(torch.arange(T))
        mask = torch.tril(torch.ones(T, T, dtype=torch.bool)).view(1, 1, T, T)
        for block in self.blocks:
            x = block(x, mask)
        return self.head(self.ln_f(x))


def make_windows(data, block_size):
    N = len(data) - block_size
    X = torch.stack([data[i:i + block_size] for i in range(N)])
    Y = torch.stack([data[i + 1:i + 1 + block_size] for i in range(N)])
    return X, Y


X, Y = make_windows(data, BLOCK)
g = torch.Generator().manual_seed(0)
model = MiniGPT()
opt = torch.optim.AdamW(model.parameters(), lr=3e-3, betas=(0.9, 0.95), weight_decay=0.01)

print(f"모델 파라미터: {sum(p.numel() for p in model.parameters()):,}")
for step in range(1, 241):
    ix = torch.randint(0, len(X), (16,), generator=g)
    logits = model(X[ix])
    loss = F.cross_entropy(logits.reshape(-1, V), Y[ix].reshape(-1))
    opt.zero_grad()
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    opt.step()
    if step % 40 == 0:
        print(f"스텝 {step:3d}  손실 {loss.item():.3f}  퍼플렉시티 {math.exp(loss.item()):6.2f}")

model.eval()
prompt = "고객이 배송"
idx = torch.tensor([encode(prompt, stoi)])
with torch.no_grad():
    for _ in range(80):
        logits = model(idx[:, -BLOCK:])[:, -1] / 0.8
        probs = torch.softmax(logits, dim=-1)
        nxt = torch.multinomial(probs, 1, generator=g)
        idx = torch.cat([idx, nxt], dim=1)
print("\n프롬프트:", prompt)
print("생성:", decode(idx[0].tolist(), itos))
