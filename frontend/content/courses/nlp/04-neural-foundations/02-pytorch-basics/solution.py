"""실습: PyTorch로 텍스트 분류기 만들기

1. TicketClassifier(nn.Module)
   - nn.EmbeddingBag(vocab_size, dim, mode="mean")
   - nn.Linear(dim, n_classes)
   - forward(flat_ids, offsets) -> 로짓 (N, n_classes). softmax 를 넣지 마세요.
2. train_epoch(model, flat_ids, offsets, y, optimizer, criterion) -> float
   - model.train(), optimizer.zero_grad(), logits, loss, backward, step
   - 배치 전체의 평균 손실을 파이썬 float 로 반환합니다.
   - 여기서는 전체 데이터를 한 배치로 씁니다.
3. evaluate(model, flat_ids, offsets, y) -> float
   - model.eval(), torch.no_grad() 안에서 정확도를 계산해 float 로 반환합니다.
   - 이 함수는 모델 파라미터를 바꾸면 안 됩니다.
"""

import numpy as np
import torch
import torch.nn as nn

torch.manual_seed(0)
rng = np.random.default_rng(0)

CLASS_WORDS = {
    "배송": ["배송", "택배", "도착", "지연", "조회", "기사", "주소", "예정"],
    "환불": ["환불", "반품", "금액", "계좌", "요청", "불량", "부족", "처리"],
    "결제": ["카드", "결제", "승인", "취소", "포인트", "오류", "중복", "입금"],
}
SHARED = ["문의", "주문", "확인", "고객", "안내"]
VOCAB = sorted({w for ws in CLASS_WORDS.values() for w in ws} | set(SHARED))
W2I = {w: i for i, w in enumerate(VOCAB)}
CLASSES = list(CLASS_WORDS)


def make_docs(n):
    docs, labels = [], []
    for _ in range(n):
        c = int(rng.integers(3))
        words = list(rng.choice(CLASS_WORDS[CLASSES[c]], size=rng.integers(3, 6), replace=False))
        words += list(rng.choice(SHARED, size=rng.integers(1, 3), replace=False))
        rng.shuffle(words)
        docs.append(words)
        labels.append(c)
    return docs, labels


def encode(docs):
    flat, offsets = [], []
    for d in docs:
        offsets.append(len(flat))
        flat.extend(W2I[w] for w in d)
    return torch.tensor(flat, dtype=torch.long), torch.tensor(offsets, dtype=torch.long)


class TicketClassifier(nn.Module):
    def __init__(self, vocab_size, dim=32, n_classes=3):
        super().__init__()
        self.embed = nn.EmbeddingBag(vocab_size, dim, mode="mean")
        self.fc = nn.Linear(dim, n_classes)

    def forward(self, flat_ids, offsets):
        return self.fc(self.embed(flat_ids, offsets))


def train_epoch(model, flat_ids, offsets, y, optimizer, criterion):
    model.train()
    optimizer.zero_grad()
    logits = model(flat_ids, offsets)
    loss = criterion(logits, y)
    loss.backward()
    optimizer.step()
    return float(loss.item())


def evaluate(model, flat_ids, offsets, y):
    model.eval()
    with torch.no_grad():
        pred = model(flat_ids, offsets).argmax(dim=1)
        return float((pred == y).float().mean().item())


if __name__ == "__main__":
    tr, ty = make_docs(180)
    va, vy = make_docs(60)
    ft, ot = encode(tr)
    fv, ov = encode(va)
    yt = torch.tensor(ty, dtype=torch.long)
    yv = torch.tensor(vy, dtype=torch.long)
    model = TicketClassifier(len(VOCAB))
    opt = torch.optim.Adam(model.parameters(), lr=0.01)
    crit = nn.CrossEntropyLoss()
    for e in range(30):
        loss = train_epoch(model, ft, ot, yt, opt, crit)
        if e % 10 == 0:
            print(e, round(loss, 4), round(evaluate(model, fv, ov, yv), 3))

# ------------------------------------------------------------------ 자가 채점
_tr, _ty = make_docs(180)
_va, _vy = make_docs(60)
_ft, _ot = encode(_tr)
_fv, _ov = encode(_va)
_yt = torch.tensor(_ty, dtype=torch.long)
_yv = torch.tensor(_vy, dtype=torch.long)

_model = TicketClassifier(len(VOCAB), dim=24, n_classes=3)
_logits = _model(_ft, _ot)
assert isinstance(_logits, torch.Tensor), "forward: 텐서(로짓)를 반환해야 합니다"
assert tuple(_logits.shape) == (180, 3), f"forward: 로짓 모양은 (문서 수, 클래스 수) 입니다. 현재 {tuple(_logits.shape)}"
assert not torch.allclose(_logits, _logits.softmax(1)), "forward: softmax 를 넣지 마세요. CrossEntropyLoss 가 내부에서 처리합니다"
assert _model.embed.weight.shape == (len(VOCAB), 24), "TicketClassifier: EmbeddingBag 차원을 확인하세요"
assert _model.fc.out_features == 3, "TicketClassifier: Linear 출력은 클래스 수"

_crit = nn.CrossEntropyLoss()
_opt = torch.optim.Adam(_model.parameters(), lr=0.01)
_first = train_epoch(_model, _ft, _ot, _yt, _opt, _crit)
assert isinstance(_first, float), "train_epoch: 평균 손실을 float 로 반환하세요"
_grad = _model.embed.weight.grad
assert _grad is not None and torch.isfinite(_grad).all(), "train_epoch: backward 후 임베딩 경사가 채워져야 합니다"
assert float(_grad.abs().sum()) > 0, "train_epoch: 임베딩 경사가 0 이면 안 됩니다"

_losses = [_first]
for _ in range(29):
    _losses.append(train_epoch(_model, _ft, _ot, _yt, _opt, _crit))
_acc = evaluate(_model, _fv, _ov, _yv)
assert _losses[0] > _losses[-1] * 2, f"train_epoch: 손실이 충분히 줄지 않았습니다({_losses[0]:.3f} → {_losses[-1]:.3f})"
assert _acc > 0.9, f"evaluate: 검증 정확도가 0.9 를 넘어야 합니다. 현재 {_acc:.3f}"

_before = [p.detach().clone() for p in _model.parameters()]
_acc2 = evaluate(_model, _fv, _ov, _yv)
assert _acc2 == _acc, "evaluate: 같은 입력이면 같은 정확도여야 합니다"
assert all(torch.equal(a, b) for a, b in zip(_before, _model.parameters())), "evaluate: 모델 파라미터를 바꾸면 안 됩니다"

_small = TicketClassifier(10, dim=8, n_classes=4)
_ids = torch.tensor([0, 1, 2, 3, 4], dtype=torch.long)
_off = torch.tensor([0, 2, 4], dtype=torch.long)
assert tuple(_small(_ids, _off).shape) == (3, 4), "TicketClassifier: 어휘·차원·클래스 수를 인자로 받아야 합니다"
print("✅ 모든 테스트 통과!")
