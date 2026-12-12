"""예제 2: nn.Linear와 SGD로 y = 3x + 2 학습하기"""

import torch
from torch import nn

torch.manual_seed(0)

x = torch.linspace(-2, 2, 100).unsqueeze(1)
y = 3 * x + 2 + 0.1 * torch.randn_like(x)

model = nn.Linear(1, 1)
loss_fn = nn.MSELoss()
optimizer = torch.optim.SGD(model.parameters(), lr=0.05)

losses: list[float] = []
for epoch in range(100):
    optimizer.zero_grad()
    pred = model(x)
    loss = loss_fn(pred, y)
    loss.backward()
    optimizer.step()
    losses.append(loss.item())

print("초기 손실:", round(losses[0], 4))
print("최종 손실:", round(losses[-1], 4))
print("학습된 weight:", round(float(model.weight), 3))
print("학습된 bias:", round(float(model.bias), 3))

model.eval()
with torch.no_grad():
    sample = torch.tensor([[1.0]])
    print("x=1 예측:", round(float(model(sample)), 3))

assert losses[-1] < losses[0] * 0.01
assert abs(float(model.weight) - 3.0) < 0.2
