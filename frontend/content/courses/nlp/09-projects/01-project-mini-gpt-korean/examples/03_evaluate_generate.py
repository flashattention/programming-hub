"""프로젝트 3단계: 생성 품질 평가.

학습한 미니 GPT의 검증 손실·퍼플렉시티를 계산하고,
greedy·top-k·고온 샘플링의 다양성과 반복을 비교합니다.
"""

import math
from collections import Counter

import torch
import torch.nn as nn
import torch.nn.functional as F

torch.manual_seed(1)
torch.set_num_threads(2)

corpus = [
    "안녕하세요 주문한 상품이 아직 도착하지 않았습니다",
    "배송 조회를 하니 물류센터에 있다고 나옵니다",
    "환불을 요청하려면 주문번호를 알려 주세요",
    "상품이 파손되어 교환이 필요합니다",
    "결제 금액이 잘못 청구되었습니다",
    "배송지를 변경하고 싶습니다",
    "고객센터 상담원이 친절하게 안내해 주었습니다",
    "주문을 취소하고 환불받고 싶습니다",
] * 5
text = "\n".join(corpus)
chars = sorted(set(text))
stoi = {c: i for i, c in enumerate(chars)}
itos = {i: c for c, i in stoi.items()}
data = torch.tensor([stoi[c] for c in text])
VOCAB, BLOCK = len(chars), 32
train, val = data[: int(len(data) * 0.9)], data[int(len(data) * 0.9) :]


class Block(nn.Module):
    def __init__(self, d, h):
        super().__init__()
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.attn = nn.MultiheadAttention(d, h, batch_first=True)
        self.ff = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d))

    def forward(self, x, mask):
        h = self.ln1(x)
        a, _ = self.attn(h, h, h, attn_mask=mask, need_weights=False)
        x = x + a
        return x + self.ff(self.ln2(x))


class MiniGPT(nn.Module):
    def __init__(self, vocab, block, d=32, h=2, layers=1):
        super().__init__()
        self.block = block
        self.tok = nn.Embedding(vocab, d)
        self.pos = nn.Embedding(block, d)
        self.blocks = nn.ModuleList([Block(d, h) for _ in range(layers)])
        self.ln = nn.LayerNorm(d)
        self.head = nn.Linear(d, vocab, bias=False)

    def forward(self, idx):
        b, t = idx.shape
        x = self.tok(idx) + self.pos(torch.arange(t))
        mask = torch.triu(torch.ones(t, t, dtype=torch.bool), diagonal=1)
        for block in self.blocks:
            x = block(x, mask)
        return self.head(self.ln(x))


def batch(src, bs=16):
    ix = torch.randint(0, len(src) - BLOCK - 1, (bs,))
    x = torch.stack([src[i : i + BLOCK] for i in ix])
    y = torch.stack([src[i + 1 : i + BLOCK + 1] for i in ix])
    return x, y


model = MiniGPT(VOCAB, BLOCK)
opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
for step in range(1, 161):
    x, y = batch(train)
    loss = F.cross_entropy(model(x).reshape(-1, VOCAB), y.reshape(-1))
    opt.zero_grad()
    loss.backward()
    opt.step()

with torch.no_grad():
    vx, vy = batch(val, bs=32)
    val_loss = F.cross_entropy(model(vx).reshape(-1, VOCAB), vy.reshape(-1)).item()
print("검증 손실:", round(val_loss, 3), "| 퍼플렉시티:", round(math.exp(val_loss), 2))


@torch.no_grad()
def generate(start="배송", n=50, temperature=1.0, top_k=None):
    idx = torch.tensor([[stoi[c] for c in start]])
    out = list(start)
    for _ in range(n):
        logits = model(idx[:, -BLOCK:])[:, -1, :] / max(temperature, 1e-6)
        if top_k:
            kth = torch.topk(logits, top_k).values[:, [-1]]
            logits = torch.where(logits < kth, torch.full_like(logits, -float("inf")), logits)
        nxt = torch.multinomial(F.softmax(logits, dim=-1), 1)
        out.append(itos[int(nxt)])
        idx = torch.cat([idx, nxt], dim=1)
    return "".join(out).replace("\n", " ")


def distinct_2(s):
    bigrams = [s[i : i + 2] for i in range(len(s) - 1)]
    return len(set(bigrams)) / max(len(bigrams), 1)


def repeated_4grams(s):
    grams = [s[i : i + 4] for i in range(len(s) - 3)]
    counts = Counter(grams)
    return sum(c - 1 for c in counts.values() if c > 1)


configs = [
    ("greedy", dict(temperature=1e-6, top_k=None)),
    ("top-k 8", dict(temperature=0.8, top_k=8)),
    ("top-k 20", dict(temperature=1.0, top_k=20)),
    ("고온", dict(temperature=1.5, top_k=None)),
]

print()
print(f"{'설정':<10}{'distinct-2':>12}{'반복 4-gram':>12}  샘플")
for name, cfg in configs:
    sample = generate(**cfg)
    print(f"{name:<10}{distinct_2(sample):>12.3f}{repeated_4grams(sample):>12}  {sample[:45]}...")

print()
print("해석:")
print("- greedy는 일관적이지만 반복·정체가 생기기 쉽습니다.")
print("- top-k는 확률 질량을 상위 k개로 제한해 이상한 토큰을 줄입니다.")
print("- 고온은 다양성이 늘지만 문법·일관성이 무너질 수 있습니다.")
print("- 자동 지표(다양성·반복)와 사람 평가를 함께 봅니다.")
