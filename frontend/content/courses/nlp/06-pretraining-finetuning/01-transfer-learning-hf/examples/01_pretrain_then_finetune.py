"""사전학습 → 헤드 교체 → 파인튜닝을 작은 모델로 체험합니다.

- 라벨 없는 문의 500건으로 임베딩+인코더를 자가 복원 학습
- 인코더를 동결하고 분류 헤드만 8건의 라벨로 학습
- 같은 8건으로 처음부터 전체 학습한 모델과 비교

실제 Hugging Face 코드는 transformers 가 필요하지만,
여기서는 같은 절차를 PyTorch 로 축소해 실행합니다.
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
    "상품": ["상품", "재고", "사이즈", "색상", "교환", "품절"],
    "쿠폰": ["쿠폰", "할인", "코드", "적용", "만료", "중복"],
}
SHARED = ["문의", "주문", "확인", "고객", "안내"]
CLASSES = list(CLASS_WORDS)
VOCAB = sorted({w for ws in CLASS_WORDS.values() for w in ws} | set(SHARED))
W2I = {w: i for i, w in enumerate(VOCAB)}
D = 24


def make_docs(n):
    docs, labels = [], []
    for _ in range(n):
        c = int(rng.integers(len(CLASSES)))
        words = list(rng.choice(CLASS_WORDS[CLASSES[c]], size=rng.integers(2, 5), replace=False))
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
    return torch.tensor(flat), torch.tensor(offsets)


def onehot(docs):
    m = torch.zeros(len(docs), len(VOCAB))
    for i, d in enumerate(docs):
        for w in d:
            m[i, W2I[w]] = 1.0
    return m


class Encoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = nn.EmbeddingBag(len(VOCAB), D, mode="mean")
        self.fc = nn.Linear(D, D)

    def forward(self, flat, offsets):
        return F.relu(self.fc(self.emb(flat, offsets)))


class Classifier(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = Encoder()
        self.head = nn.Linear(D, len(CLASSES))

    def forward(self, flat, offsets):
        return self.head(self.encoder(flat, offsets))


# 1) 라벨 없는 데이터로 복원 학습
unlabeled, _ = make_docs(500)
fu, ou = encode(unlabeled)
target = onehot(unlabeled)
encoder = Encoder()
decoder = nn.Linear(D, len(VOCAB))
opt = torch.optim.Adam(list(encoder.parameters()) + list(decoder.parameters()), lr=0.01)
for step in range(300):
    recon = decoder(encoder(fu, ou))
    loss = F.binary_cross_entropy_with_logits(recon, target)
    opt.zero_grad()
    loss.backward()
    opt.step()
print(f"사전학습 복원 손실: {loss.item():.4f}")

# 2) 헤드만 학습 (인코더 동결)
train_docs, train_y = make_docs(8)
test_docs, test_y = make_docs(200)
ft, ot = encode(train_docs)
fv, ov = encode(test_docs)
yt = torch.tensor(train_y)
yv = torch.tensor(test_y)

model = Classifier()
model.encoder.load_state_dict(encoder.state_dict())
for p in model.encoder.parameters():
    p.requires_grad = False
opt = torch.optim.Adam(model.head.parameters(), lr=0.05)
crit = nn.CrossEntropyLoss()
for step in range(150):
    loss = crit(model(ft, ot), yt)
    opt.zero_grad()
    loss.backward()
    opt.step()
with torch.no_grad():
    acc_frozen = float((model(fv, ov).argmax(1) == yv).float().mean())

# 3) 같은 라벨로 처음부터 전체 학습
scratch = Classifier()
opt = torch.optim.Adam(scratch.parameters(), lr=0.01)
for step in range(150):
    loss = crit(scratch(ft, ot), yt)
    opt.zero_grad()
    loss.backward()
    opt.step()
with torch.no_grad():
    acc_scratch = float((scratch(fv, ov).argmax(1) == yv).float().mean())

print(f"라벨 {len(train_docs)}건으로 학습")
print(f"  사전학습 + 동결 헤드: 정확도 {acc_frozen:.3f}")
print(f"  처음부터 전체 학습  : 정확도 {acc_scratch:.3f}")
print("라벨이 적을 때 사전학습 표현이 유리한 경향을 확인합니다.")
print("(작은 합성 데이터의 결과이므로 실제 과제에서 항상 같지는 않습니다.)")
