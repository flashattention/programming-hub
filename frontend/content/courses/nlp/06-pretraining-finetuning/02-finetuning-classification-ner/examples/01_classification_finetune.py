"""작은 트랜스포머 인코더로 문의 분류를 파인튜닝합니다.

- 평균 풀링 + 선형 헤드
- 학습·평가 손실, 정확도, macro F1, 혼동 행렬
- transformers 없이 PyTorch 로 같은 절차를 축소
"""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

torch.manual_seed(0)
rng = np.random.default_rng(0)

CLASS_WORDS = {
    "배송": ["배송", "택배", "도착", "지연", "기사", "주소"],
    "환불": ["환불", "반품", "금액", "계좌", "불량", "처리"],
    "결제": ["카드", "결제", "승인", "취소", "포인트", "오류"],
    "회원": ["회원", "가입", "탈퇴", "비밀번호", "로그인", "정보"],
}
SHARED = ["문의", "주문", "확인", "고객", "안내"]
CLASSES = list(CLASS_WORDS)
PAD, VOCAB = 0, 30
W2I = {w: i + 1 for i, w in enumerate(sorted({w for ws in CLASS_WORDS.values() for w in ws} | set(SHARED)))}
MAXLEN = 8


def make_docs(n):
    docs, labels = [], []
    for _ in range(n):
        c = int(rng.integers(len(CLASSES)))
        words = list(rng.choice(CLASS_WORDS[CLASSES[c]], size=rng.integers(3, 6), replace=False))
        words += list(rng.choice(SHARED, size=rng.integers(1, 3), replace=False))
        rng.shuffle(words)
        docs.append(words[:MAXLEN])
        labels.append(c)
    return docs, labels


def encode(docs):
    ids = torch.full((len(docs), MAXLEN), PAD, dtype=torch.long)
    mask = torch.zeros(len(docs), MAXLEN, dtype=torch.long)
    for i, d in enumerate(docs):
        for j, w in enumerate(d):
            ids[i, j] = W2I[w]
            mask[i, j] = 1
    return ids, mask


class TinyTransformerClassifier(nn.Module):
    def __init__(self, n_labels=4, d=32, heads=4, layers=2):
        super().__init__()
        self.tok = nn.Embedding(VOCAB, d, padding_idx=PAD)
        self.pos = nn.Embedding(MAXLEN, d)
        layer = nn.TransformerEncoderLayer(d, heads, dim_feedforward=64,
                                           dropout=0.0, batch_first=True)
        self.encoder = nn.TransformerEncoder(layer, layers)
        self.head = nn.Linear(d, n_labels)

    def forward(self, ids, mask):
        x = self.tok(ids) + self.pos(torch.arange(ids.shape[1]))
        x = self.encoder(x, src_key_padding_mask=~mask.bool())
        m = mask.unsqueeze(-1).float()
        pooled = (x * m).sum(1) / m.sum(1).clamp(min=1e-9)
        return self.head(pooled)


def macro_f1(y_true, y_pred, n_classes=4):
    f1s = []
    for c in range(n_classes):
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == c and p == c)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != c and p == c)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == c and p != c)
        f1s.append(2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0)
    return float(np.mean(f1s))


train_docs, train_y = make_docs(320)
test_docs, test_y = make_docs(120)
xt, mt = encode(train_docs)
xv, mv = encode(test_docs)
yt = torch.tensor(train_y)
yv = torch.tensor(test_y)

model = TinyTransformerClassifier()
opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.01)
g = torch.Generator().manual_seed(0)
for step in range(1, 301):
    ix = torch.randint(0, len(xt), (32,), generator=g)
    logits = model(xt[ix], mt[ix])
    loss = F.cross_entropy(logits, yt[ix])
    opt.zero_grad()
    loss.backward()
    opt.step()
    if step % 75 == 0:
        model.eval()
        with torch.no_grad():
            pred = model(xv, mv).argmax(1)
        model.train()
        print(f"스텝 {step:3d}  손실 {loss.item():.3f}  테스트 정확도 "
              f"{float((pred == yv).float().mean()):.3f}")

model.eval()
with torch.no_grad():
    logits = model(xv, mv)
    pred = logits.argmax(1).tolist()
print("\n최종 macro F1:", round(macro_f1(test_y, pred), 3))
cm = np.zeros((4, 4), dtype=int)
for t, p in zip(test_y, pred):
    cm[t, p] += 1
print("혼동 행렬(행=정답, 열=예측):")
print(cm)
