"""nn.Module MLP를 PyTorch로 학습한다.

make_moons 데이터(2차원, 2클래스)를 사용해
nn.Sequential, CrossEntropyLoss, Adam, DataLoader, 학습/평가 루프를 확인한다.
"""

import numpy as np
import torch
from sklearn.datasets import make_moons
from torch.utils.data import DataLoader, TensorDataset

torch.manual_seed(0)
np.random.seed(0)

X, y = make_moons(n_samples=400, noise=0.2, random_state=0)
X = torch.tensor(X, dtype=torch.float32)
y = torch.tensor(y, dtype=torch.long)
Xtr, ytr = X[:320], y[:320]
Xva, yva = X[320:], y[320:]

loader = DataLoader(TensorDataset(Xtr, ytr), batch_size=32, shuffle=True)

model = torch.nn.Sequential(
    torch.nn.Linear(2, 16),
    torch.nn.ReLU(),
    torch.nn.Linear(16, 16),
    torch.nn.ReLU(),
    torch.nn.Linear(16, 2),
)
criterion = torch.nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=0.01)

print("=== MLP on make_moons ===")
for epoch in range(60):
    model.train()
    total, n = 0.0, 0
    for xb, yb in loader:
        optimizer.zero_grad()
        logits = model(xb)
        loss = criterion(logits, yb)
        loss.backward()
        optimizer.step()
        total += loss.item() * len(xb)
        n += len(xb)
    if epoch % 10 == 0 or epoch == 59:
        model.eval()
        with torch.no_grad():
            acc = (model(Xva).argmax(1) == yva).float().mean().item()
        print(f"  에포크 {epoch + 1:2d}: 학습 손실 {total / n:.4f}  검증 정확도 {acc:.3f}")

model.eval()
with torch.no_grad():
    logits = model(Xva)
    pred = logits.argmax(1)
    prob = logits.softmax(1)
print("\n  예시 확률:", prob[:3].tolist())
print("  예측:", pred[:10].tolist(), "정답:", yva[:10].tolist())
print("  파라미터 수:", sum(p.numel() for p in model.parameters()))
print("\n→ torch.no_grad() 안에서는 계산 그래프를 만들지 않아 평가가 빠르고 메모리를 적게 씁니다.")
