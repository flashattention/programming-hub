"""프로젝트 2단계: 문자 단위 미니 GPT 학습.

BPE 대신 문자 단위로 토큰화해 학습을 단순·결정적으로 만듭니다.
구조(디코더 전용 트랜스포머, causal mask, 다음 토큰 예측)는 BPE 모델과 같습니다.
"""

import math

import torch
import torch.nn as nn
import torch.nn.functional as F

torch.manual_seed(0)
torch.set_num_threads(2)

corpus = [
    "안녕하세요 주문한 상품이 아직 도착하지 않았습니다",
    "배송 조회를 하니 물류센터에 있다고 나옵니다",
    "환불을 요청하려면 주문번호를 알려 주세요",
    "상품이 파손되어 교환이 필요합니다",
    "결제 금액이 잘못 청구되었습니다",
    "배송지를 변경하고 싶습니다",
    "고객센터 상담원이 친절하게 안내해 주었습니다",
    "리뷰 작성 이벤트에 참여하고 싶습니다",
    "쿠폰이 적용되지 않아 다시 문의드립니다",
    "주문을 취소하고 환불받고 싶습니다",
    "배송이 너무 늦어서 환불하고 싶어요",
    "상품 상태를 확인하고 다시 연락드리겠습니다",
] * 4
text = "\n".join(corpus)
chars = sorted(set(text))
stoi = {ch: i for i, ch in enumerate(chars)}
itos = {i: ch for ch, i in stoi.items()}
data = torch.tensor([stoi[ch] for ch in text], dtype=torch.long)
split = int(len(data) * 0.9)
train_data, val_data = data[:split], data[split:]
VOCAB, BLOCK = len(chars), 32

print("문자 수:", len(text), "| 어휘:", VOCAB, "| 학습/검증:", len(train_data), len(val_data))


class Block(nn.Module):
    def __init__(self, d, heads):
        super().__init__()
        self.ln1 = nn.LayerNorm(d)
        self.attn = nn.MultiheadAttention(d, heads, batch_first=True)
        self.ln2 = nn.LayerNorm(d)
        self.ff = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d))

    def forward(self, x, mask):
        h = self.ln1(x)
        a, _ = self.attn(h, h, h, attn_mask=mask, need_weights=False)
        x = x + a
        return x + self.ff(self.ln2(x))


class MiniGPT(nn.Module):
    def __init__(self, vocab, block, d=48, heads=4, layers=2):
        super().__init__()
        self.block = block
        self.tok = nn.Embedding(vocab, d)
        self.pos = nn.Embedding(block, d)
        self.blocks = nn.ModuleList([Block(d, heads) for _ in range(layers)])
        self.ln = nn.LayerNorm(d)
        self.head = nn.Linear(d, vocab, bias=False)
        self.apply(self._init)

    @staticmethod
    def _init(m):
        if isinstance(m, (nn.Linear, nn.Embedding)):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)
            if isinstance(m, nn.Linear) and m.bias is not None:
                nn.init.zeros_(m.bias)

    def forward(self, idx):
        b, t = idx.shape
        x = self.tok(idx) + self.pos(torch.arange(t, device=idx.device))
        mask = torch.triu(torch.ones(t, t, dtype=torch.bool), diagonal=1).to(idx.device)
        for block in self.blocks:
            x = block(x, mask)
        return self.head(self.ln(x))


def batch(split_data, bs=16):
    ix = torch.randint(0, len(split_data) - BLOCK - 1, (bs,))
    x = torch.stack([split_data[i : i + BLOCK] for i in ix])
    y = torch.stack([split_data[i + 1 : i + BLOCK + 1] for i in ix])
    return x, y


model = MiniGPT(VOCAB, BLOCK)
opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
losses = []
for step in range(1, 251):
    x, y = batch(train_data)
    logits = model(x)
    loss = F.cross_entropy(logits.reshape(-1, VOCAB), y.reshape(-1))
    opt.zero_grad()
    loss.backward()
    opt.step()
    losses.append(loss.item())
    if step % 50 == 0:
        with torch.no_grad():
            vx, vy = batch(val_data)
            val = F.cross_entropy(model(vx).reshape(-1, VOCAB), vy.reshape(-1))
        print(f"step {step:3d} | train {loss.item():.3f} | val {val.item():.3f}")

print("초기 손실:", round(losses[0], 3), "| 최종 손실:", round(losses[-1], 3))
print("검증 퍼플렉시티:", round(math.exp(val.item()), 2))


@torch.no_grad()
def generate(start="배송", n=60, temperature=0.8, top_k=8):
    idx = torch.tensor([[stoi[c] for c in start]], dtype=torch.long)
    out = list(start)
    for _ in range(n):
        logits = model(idx[:, -BLOCK:])[:, -1, :] / max(temperature, 1e-6)
        if top_k:
            values, _ = torch.topk(logits, top_k)
            logits[logits < values[:, [-1]]] = -float("inf")
        probs = F.softmax(logits, dim=-1)
        nxt = torch.multinomial(probs, 1)
        out.append(itos[int(nxt)])
        idx = torch.cat([idx, nxt], dim=1)
    return "".join(out)


print()
print("생성 예:")
for _ in range(3):
    print(" ", generate(temperature=0.8, top_k=8).replace("\n", " "))
print()
print("관찰:")
print("- 손실이 내려가면 모델이 말뭉치의 문자 패턴을 학습한 것입니다.")
print("- 문자 단위 모델은 어휘가 작고 빠르지만, 긴 문장의 일관성은 약합니다.")
print("- 다음 단계에서 BPE 토큰·더 많은 데이터·더 큰 모델로 확장합니다.")
