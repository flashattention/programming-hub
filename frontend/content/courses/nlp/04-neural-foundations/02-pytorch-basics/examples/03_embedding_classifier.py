"""EmbeddingBag 텍스트 분류기.

고객 문의를 배송·환불·결제로 분류한다. 문장을 토큰 번호의 가방으로 만들고,
EmbeddingBag(mean)으로 문장 벡터를 얻은 뒤 Linear로 클래스 로짓을 낸다.
패딩 없이 flat ids + offsets 로 배치를 구성한다.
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
C2I = {c: i for i, c in enumerate(CLASSES)}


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


train_docs, train_y = make_docs(240)
val_docs, val_y = make_docs(60)
flat_tr, off_tr = encode(train_docs)
flat_va, off_va = encode(val_docs)
ytr = torch.tensor(train_y, dtype=torch.long)
yva = torch.tensor(val_y, dtype=torch.long)


class TicketClassifier(nn.Module):
    def __init__(self, vocab_size, dim=32, n_classes=3):
        super().__init__()
        self.embed = nn.EmbeddingBag(vocab_size, dim, mode="mean")
        self.fc = nn.Linear(dim, n_classes)

    def forward(self, flat_ids, offsets):
        return self.fc(self.embed(flat_ids, offsets))


model = TicketClassifier(len(VOCAB))
criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=0.01)

print(f"어휘 {len(VOCAB)}개, 학습 {len(train_docs)}건, 검증 {len(val_docs)}건")
for epoch in range(40):
    model.train()
    optimizer.zero_grad()
    logits = model(flat_tr, off_tr)
    loss = criterion(logits, ytr)
    loss.backward()
    optimizer.step()
    if epoch % 10 == 0 or epoch == 39:
        model.eval()
        with torch.no_grad():
            acc = (model(flat_va, off_va).argmax(1) == yva).float().mean().item()
        print(f"  에포크 {epoch + 1:2d}: 손실 {loss.item():.4f}  검증 정확도 {acc:.3f}")

model.eval()
with torch.no_grad():
    logits = model(flat_va, off_va)
    pred = logits.argmax(1)
    prob = logits.softmax(1)
print("\n=== 예시 ===")
for i in range(4):
    print(f"  {' '.join(val_docs[i]):<35} → {CLASSES[int(pred[i])]} ({prob[i, pred[i]]:.2f})  정답 {CLASSES[val_y[i]]}")

print("\n=== 임베딩 가중치 확인 ===")
print("  embedding.weight:", tuple(model.embed.weight.shape))
print("  fc.weight       :", tuple(model.fc.weight.shape))
print("  → 문장은 단어 임베딩의 평균입니다. 어순은 버리지만 빠르고 강한 베이스라인입니다.")
