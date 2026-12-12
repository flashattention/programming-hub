"""동결, 헤드 교체, 학습 가능 파라미터 수, 경사 흐름을 확인합니다.

Hugging Face 에서는 model.base_model 을 동결하고
AutoModelForSequenceClassification 의 classifier 를 교체하는 일이 흔합니다.
같은 개념을 작은 PyTorch 모델로 보여 줍니다.
"""

import torch
import torch.nn as nn

torch.manual_seed(0)


class TinyEncoder(nn.Module):
    def __init__(self, d_in=16, d=16):
        super().__init__()
        self.fc1 = nn.Linear(d_in, d)
        self.fc2 = nn.Linear(d, d)

    def forward(self, x):
        return torch.relu(self.fc2(torch.relu(self.fc1(x))))


class TinyClassifier(nn.Module):
    def __init__(self, n_labels=3):
        super().__init__()
        self.encoder = TinyEncoder()
        self.classifier = nn.Linear(16, n_labels)

    def forward(self, x):
        return self.classifier(self.encoder(x))


def count_trainable(model):
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def count_all(model):
    return sum(p.numel() for p in model.parameters())


model = TinyClassifier(n_labels=3)
print("전체 파라미터:", count_all(model), "학습 가능:", count_trainable(model))

# 헤드 교체: 기존 classifier 를 버리고 새로 만듭니다.
old = model.classifier
model.classifier = nn.Linear(16, 5)
print("헤드 교체:", tuple(old.weight.shape), "→", tuple(model.classifier.weight.shape))
print("새 헤드가 다른 모양으로 초기화되었는가:",
      old.weight.shape != model.classifier.weight.shape)

# 인코더 동결
for p in model.encoder.parameters():
    p.requires_grad = False
print("\n인코더 동결 후 학습 가능:", count_trainable(model), "/", count_all(model))

x = torch.randn(8, 16)
y = torch.randint(0, 5, (8,))
opt = torch.optim.Adam([p for p in model.parameters() if p.requires_grad], lr=0.01)
loss = nn.CrossEntropyLoss()(model(x), y)
loss.backward()

print("인코더 fc1 경사:", model.encoder.fc1.weight.grad)
print("헤드 경사 존재:", model.classifier.weight.grad is not None,
      "노름:", round(float(model.classifier.weight.grad.norm()), 4))

# 동결 해제
for p in model.encoder.parameters():
    p.requires_grad = True
model.zero_grad()
loss = nn.CrossEntropyLoss()(model(x), y)
loss.backward()
print("\n동결 해제 후 학습 가능:", count_trainable(model))
print("인코더 fc1 경사 노름:", round(float(model.encoder.fc1.weight.grad.norm()), 5))

# 층별 동결: 첫 층만 고정
model2 = TinyClassifier(n_labels=3)
for p in model2.encoder.fc1.parameters():
    p.requires_grad = False
print("\n첫 층만 동결한 학습 가능 파라미터:", count_trainable(model2))
