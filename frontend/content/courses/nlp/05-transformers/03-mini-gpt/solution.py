"""실습: 미니 GPT (TODO를 채우세요)

구현할 것
1. make_windows(data, block_size) -> (X, Y)
   - data: 1차원 LongTensor. X[i] = data[i:i+block], Y[i] = data[i+1:i+1+block].
2. MiniGPT.forward(idx) -> 로짓 (B, T, V)
   - 토큰 임베딩 + 위치 임베딩, 블록 통과, 최종 LayerNorm, head.
   - 인과 마스크를 만들어 각 블록에 넘깁니다.
3. lm_loss(logits, targets) -> 스칼라 텐서
   - (B, T, V) 로짓과 (B, T) 정수를 받아 교차 엔트로피를 계산합니다.
4. sample_next(logits, temperature=1.0, top_k=None, generator=None) -> int
   - temperature 로 나누고, top_k 가 있으면 상위 k개만 남긴 뒤 소프트맥스에서 하나 샘플링.
   - temperature <= 0 이면 argmax.
"""

import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from corpus import TEXT, build_vocab, decode, encode

chars, stoi, itos = build_vocab()
V = len(chars)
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
    n = len(data) - block_size
    X = torch.stack([data[i:i + block_size] for i in range(n)])
    Y = torch.stack([data[i + 1:i + 1 + block_size] for i in range(n)])
    return X, Y


def lm_loss(logits, targets):
    return F.cross_entropy(logits.reshape(-1, logits.shape[-1]), targets.reshape(-1))


def sample_next(logits, temperature=1.0, top_k=None, generator=None):
    if temperature <= 0:
        return int(logits.argmax())
    logits = logits / temperature
    if top_k is not None and top_k < logits.numel():
        values, indices = torch.topk(logits, top_k)
        filtered = torch.full_like(logits, float("-inf"))
        filtered[indices] = values
        logits = filtered
    probs = torch.softmax(logits, dim=-1)
    return int(torch.multinomial(probs, 1, generator=generator))


if __name__ == "__main__":
    data = torch.tensor(encode(TEXT, stoi), dtype=torch.long)
    X, Y = make_windows(data, BLOCK)
    model = MiniGPT()
    print("윈도:", tuple(X.shape), tuple(Y.shape))
    print("로짓:", tuple(model(X[:2]).shape))
    print("손실:", float(lm_loss(model(X[:2]), Y[:2]).detach()))

# ------------------------------------------------------------------ 자가 채점
_data = torch.arange(10)
_X, _Y = make_windows(_data, 4)
assert _X.shape == (6, 4) and _Y.shape == (6, 4), "make_windows: (len(data)-block, block) 모양"
assert torch.equal(_X[0], torch.tensor([0, 1, 2, 3])), "make_windows: X[0] = data[0:4]"
assert torch.equal(_Y[0], torch.tensor([1, 2, 3, 4])), "make_windows: Y 는 한 칸 이동한 정답"
assert torch.equal(_X[-1], torch.tensor([5, 6, 7, 8])), "make_windows: 마지막 윈도"
assert torch.equal(_Y[-1], torch.tensor([6, 7, 8, 9])), "make_windows: 마지막 정답"

torch.manual_seed(0)
_model = MiniGPT()
_idx = torch.randint(0, V, (2, 8))
_logits = _model(_idx)
assert tuple(_logits.shape) == (2, 8, V), f"forward: 로짓은 (B, T, V). 현재 {tuple(_logits.shape)}"
assert _model.head.weight is _model.tok.weight, "MiniGPT: 출력 헤드와 토큰 임베딩의 가중치를 공유하세요"
assert _model.pos.weight.shape == (BLOCK, D), "MiniGPT: 위치 임베딩 크기는 block_size"

_logits2 = _model(torch.cat([_idx[:, :-1], torch.randint(0, V, (2, 1))], dim=1))
assert torch.allclose(_logits[:, :-1], _logits2[:, :-1], atol=1e-6), \
    "forward: 인과 마스크가 없으면 미래 토큰을 바꿀 때 과거 로짓도 변합니다"

_uniform = torch.zeros(2, 3, 5)
_loss_uniform = lm_loss(_uniform, torch.zeros(2, 3, dtype=torch.long))
assert torch.isclose(_loss_uniform, torch.tensor(math.log(5)), atol=1e-5), \
    "lm_loss: 균등 로짓의 손실은 log(V) 입니다"
_hot = torch.full((1, 2, 5), -10.0)
_hot[0, :, 2] = 10.0
assert lm_loss(_hot, torch.full((1, 2), 2)).item() < 1e-3, "lm_loss: 정답 로짓이 크면 손실이 0에 가깝습니다"
assert lm_loss(_hot, torch.full((1, 2), 2)).dim() == 0, "lm_loss: 스칼라 텐서를 반환하세요"

_logits = torch.tensor([0.1, 2.0, -1.0, 0.5, 0.0])
assert sample_next(_logits, top_k=1) == 1, "sample_next: top_k=1 이면 argmax"
assert sample_next(_logits, temperature=0.0) == 1, "sample_next: temperature<=0 이면 argmax"
_g1 = torch.Generator().manual_seed(7)
_g2 = torch.Generator().manual_seed(7)
assert sample_next(_logits, temperature=0.8, top_k=3, generator=_g1) == \
       sample_next(_logits, temperature=0.8, top_k=3, generator=_g2), \
    "sample_next: 같은 시드의 generator 면 같은 토큰이 나와야 합니다"
_g = torch.Generator().manual_seed(1)
_picks = {sample_next(_logits, temperature=1.0, top_k=2, generator=_g) for _ in range(40)}
assert _picks <= {1, 3}, f"sample_next: top_k=2 는 상위 두 토큰만 골라야 합니다. 현재 {_picks}"

# 짧은 학습으로 손실이 실제로 줄어드는지 확인
_data = torch.tensor(encode(TEXT, stoi), dtype=torch.long)
_X, _Y = make_windows(_data, BLOCK)
torch.manual_seed(0)
_m = MiniGPT()
_opt = torch.optim.AdamW(_m.parameters(), lr=3e-3, betas=(0.9, 0.95))
_g = torch.Generator().manual_seed(0)
_losses = []
for _step in range(150):
    _ix = torch.randint(0, len(_X), (16,), generator=_g)
    _l = lm_loss(_m(_X[_ix]), _Y[_ix])
    _opt.zero_grad()
    _l.backward()
    torch.nn.utils.clip_grad_norm_(_m.parameters(), 1.0)
    _opt.step()
    _losses.append(float(_l.detach()))
assert _losses[-1] < _losses[0] * 0.6, \
    f"학습: 손실이 충분히 줄지 않았습니다({_losses[0]:.3f} → {_losses[-1]:.3f})"

_m.eval()
_prompt = torch.tensor([encode("고객이 배송", stoi)])
_g = torch.Generator().manual_seed(3)
with torch.no_grad():
    for _ in range(20):
        _next = sample_next(_m(_prompt[:, -BLOCK:])[0, -1], temperature=0.8, generator=_g)
        _prompt = torch.cat([_prompt, torch.tensor([[_next]])], dim=1)
assert _prompt.shape == (1, len("고객이 배송") + 20), "생성: 20개 토큰이 추가되어야 합니다"
assert all(0 <= int(i) < V for i in _prompt[0]), "생성: 모든 토큰 ID 가 어휘 범위 안이어야 합니다"

print("✅ 모든 테스트 통과!")
