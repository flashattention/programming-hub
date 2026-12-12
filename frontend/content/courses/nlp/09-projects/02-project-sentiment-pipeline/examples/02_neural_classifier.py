"""프로젝트 2-2: 임베딩백 신경망 분류기.

어절 토큰을 임베딩하고 평균을 내 분류하는 작은 신경망을 학습합니다.
TF-IDF 기준선과 같은 데이터·분할에서 비교합니다.
"""

from collections import Counter

import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.model_selection import train_test_split

torch.manual_seed(0)
torch.set_num_threads(2)

reviews = [
    ("배송이 하루 만에 와서 만족합니다", 1), ("포장이 꼼꼼하고 상품 상태가 좋아요", 1),
    ("가격 대비 품질이 훌륭합니다", 1), ("상담원이 친절하게 안내해 주었습니다", 1),
    ("재구매할 의사가 있습니다", 1), ("설명과 실제 상품이 일치합니다", 1),
    ("배송이 빨라서 기분이 좋았어요", 1), ("선물용으로도 충분히 좋습니다", 1),
    ("무난하게 사용하고 있습니다", 1), ("가볍고 휴대하기 편합니다", 1),
    ("교환 처리가 빠르고 좋았습니다", 1), ("품질이 기대 이상입니다", 1),
    ("배송이 정말 빨라요", 1), ("포장이 예뻐서 선물하기 좋아요", 1),
    ("사용법이 간단해서 편리합니다", 1), ("가격 대비 만족스러운 선택입니다", 1),
    ("상품 상태가 새것처럼 깨끗합니다", 1), ("문의에 빠르게 답변해 주셨어요", 1),
    ("크기와 색상이 사진과 같아요", 1), ("배송 추적이 자세해서 좋았습니다", 1),
    ("포장이 찢어져서 실망했습니다", 0), ("배송이 너무 늦어서 화가 납니다", 0),
    ("상품이 설명과 달라요", 0), ("환불이 아직 처리되지 않았습니다", 0),
    ("가격이 너무 비싸요", 0), ("상담원 응대가 불친절했습니다", 0),
    ("다시는 사지 않을 겁니다", 0), ("상품이 파손되어 도착했습니다", 0),
    ("쿠폰이 적용되지 않아 불편했습니다", 0), ("사이즈가 맞지 않아 반품합니다", 0),
    ("품질이 좋지 않아요", 0), ("주문한 색상과 다른 상품이 왔어요", 0),
    ("배송이 일주일이나 걸렸어요", 0), ("포장이 엉망이라 실망했습니다", 0),
    ("사용법이 어려워서 불편합니다", 0), ("가격에 비해 품질이 떨어집니다", 0),
    ("상품에 흠집이 있어서 교환합니다", 0), ("문의해도 답변이 없어서 답답했어요", 0),
    ("크기와 색상이 사진과 달라요", 0), ("배송 추적이 업데이트되지 않았습니다", 0),
    ("배송은 늦었지만 상품은 좋아요", 1), ("가격은 비싸지만 품질은 만족합니다", 1),
    ("포장은 아쉽지만 내용은 괜찮아요", 1), ("상품은 좋은데 배송이 너무 느렸어요", 0),
    ("친절했지만 문제 해결은 안 됐어요", 0), ("사용법이 어려워서 적응이 필요합니다", 0),
]


def tokenize(text):
    return text.replace(".", " ").replace(",", " ").split()


train, test = train_test_split(reviews, test_size=0.3, random_state=2, stratify=[y for _, y in reviews])

vocab = {"<pad>": 0, "<unk>": 1}
for text, _ in train:
    for token in tokenize(text):
        if token not in vocab:
            vocab[token] = len(vocab)


def encode(text):
    return torch.tensor([vocab.get(t, 1) for t in tokenize(text)], dtype=torch.long)


def pack(items):
    xs = [encode(t) for t, _ in items]
    lengths = torch.tensor([len(x) for x in xs])
    flat = torch.cat(xs)
    offsets = torch.tensor([0] + lengths.cumsum(0).tolist()[:-1])
    return flat, offsets, torch.tensor([y for _, y in items])


train_x, train_off, train_y = pack(train)
test_x, test_off, test_y = pack(test)


class SentimentNet(nn.Module):
    def __init__(self, vocab_size, dim=32):
        super().__init__()
        self.emb = nn.EmbeddingBag(vocab_size, dim, mode="mean")
        self.fc = nn.Sequential(nn.Linear(dim, 16), nn.ReLU(), nn.Linear(16, 2))

    def forward(self, x, offsets):
        return self.fc(self.emb(x, offsets))


model = SentimentNet(len(vocab))
opt = torch.optim.AdamW(model.parameters(), lr=0.01, weight_decay=0.01)
for step in range(1, 401):
    logits = model(train_x, train_off)
    loss = F.cross_entropy(logits, train_y)
    opt.zero_grad()
    loss.backward()
    opt.step()
    if step % 100 == 0:
        print(f"step {step:3d} loss {loss.item():.3f}")

with torch.no_grad():
    logits = model(test_x, test_off)
    pred = logits.argmax(-1)
    acc = (pred == test_y).float().mean().item()

print()
print("테스트 정확도:", round(acc, 3))
print("예측 분포:", dict(Counter(pred.tolist())), "| 실제:", dict(Counter(test_y.tolist())))
print()
print("오분류:")
for (text, gold), got in zip(test, pred.tolist()):
    if gold != got:
        print(f"  '{text}' gold={'긍정' if gold else '부정'} pred={'긍정' if got else '부정'}")
print()
print("관찰:")
print("- 임베딩백은 어순을 무시합니다. '늦었지만 좋아요' 같은 대조를 놓칩니다.")
print("- 작은 데이터에서는 TF-IDF 기준선이 더 안정적일 수 있습니다.")
print("- 같은 분할·지표로 비교하고, 오류 유형을 함께 봅니다.")
