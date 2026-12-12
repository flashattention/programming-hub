"""예제 3: 작은 신경망으로 이진 분류하고 정확도 평가하기"""

import torch
from sklearn.datasets import make_blobs
from torch import nn

torch.manual_seed(0)

X_np, y_np = make_blobs(
    n_samples=300,
    centers=2,
    n_features=2,
    cluster_std=1.0,
    random_state=42,
)
X = torch.tensor(X_np, dtype=torch.float32)
y = torch.tensor(y_np, dtype=torch.float32).unsqueeze(1)

model = nn.Sequential(
    nn.Linear(2, 8),
    nn.ReLU(),
    nn.Linear(8, 1),
    nn.Sigmoid(),
)
loss_fn = nn.BCELoss()
optimizer = torch.optim.SGD(model.parameters(), lr=0.1)

for epoch in range(100):
    model.train()
    optimizer.zero_grad()
    output = model(X)
    loss = loss_fn(output, y)
    loss.backward()
    optimizer.step()

model.eval()
with torch.no_grad():
    proba = model(X)
    pred = (proba >= 0.5).float()
    accuracy = float((pred == y).float().mean())

print("최종 손실:", round(float(loss), 4))
print("정확도:", round(accuracy, 3))
print("예시 확률:", [round(float(p), 3) for p in proba[:5].squeeze(1)])

assert accuracy >= 0.95
