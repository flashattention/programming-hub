"""지식 증류와 크기 기반 가지치기를 작은 모델로 확인합니다.

- 4개 클러스터 분류 데이터
- 큰 교사(64 은닉) → 작은 학생(16 은닉) 증류
- 같은 학생을 정답 라벨만으로 학습한 것과 비교
- 학생 가중치 50%를 크기 기반으로 가지치기
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

torch.manual_seed(0)
g = torch.Generator().manual_seed(0)


def make_data(n):
    centers = torch.tensor([
        [2.0, 0, 0, 0, 0, 0, 0, 0],
        [-2.0, 0, 0, 0, 0, 0, 0, 0],
        [0, 2.0, 0, 0, 0, 0, 0, 0],
        [0, -2.0, 0, 0, 0, 0, 0, 0],
    ])
    y = torch.randint(0, 4, (n,), generator=g)
    X = centers[y] + 0.5 * torch.randn(n, 8, generator=g)
    return X, y


Xtr, ytr = make_data(600)
Xte, yte = make_data(300)


def mlp(hidden):
    return nn.Sequential(nn.Linear(8, hidden), nn.ReLU(), nn.Linear(hidden, hidden),
                         nn.ReLU(), nn.Linear(hidden, 4))


def train(model, epochs=300, teacher=None, T=2.0, alpha=0.5):
    opt = torch.optim.Adam(model.parameters(), lr=0.01)
    for _ in range(epochs):
        logits = model(Xtr)
        ce = F.cross_entropy(logits, ytr)
        if teacher is None:
            loss = ce
        else:
            with torch.no_grad():
                t_logits = teacher(Xtr)
            kd = F.kl_div(F.log_softmax(logits / T, -1),
                          F.softmax(t_logits / T, -1),
                          reduction="batchmean") * T ** 2
            loss = alpha * ce + (1 - alpha) * kd
        opt.zero_grad()
        loss.backward()
        opt.step()
    return model


def accuracy(model):
    with torch.no_grad():
        return float((model(Xte).argmax(1) == yte).float().mean())


teacher = train(mlp(64))
student_kd = train(mlp(16), teacher=teacher)
student_ce = train(mlp(16))

print("교사(64) 정확도:", round(accuracy(teacher), 3))
print("학생(16) 정답만 학습:", round(accuracy(student_ce), 3))
print("학생(16) 증류:", round(accuracy(student_kd), 3))

# 크기 기반 가지치기: 학생의 첫 층 가중치 50%를 0으로
with torch.no_grad():
    W = student_kd[0].weight
    threshold = torch.quantile(W.abs().flatten(), 0.5)
    mask = W.abs() >= threshold
    W.mul_(mask)
    sparsity = float((W == 0).float().mean())

print("\n가지치기 후 희소 비율:", round(sparsity, 3))
print("가지치기 후 정확도:", round(accuracy(student_kd), 3))
print("조밀 행렬 곱은 0을 건너뛰지 않으므로, 실제 속도는 희소 커널이 있어야 개선됩니다.")
