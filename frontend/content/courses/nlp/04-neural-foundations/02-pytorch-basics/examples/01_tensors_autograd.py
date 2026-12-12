"""텐서와 autograd의 기본.

1) 텐서 생성·모양·브로드캐스팅
2) 자동 미분과 경사 누적
3) no_grad / detach
4) 아주 작은 선형 회귀를 SGD로 학습
"""

import torch

print("=== 텐서 ===")
a = torch.tensor([[1.0, 2.0], [3.0, 4.0]])
print("  shape:", a.shape, "dtype:", a.dtype, "device:", a.device)
print("  전치:", a.T)
print("  브로드캐스팅:", (a + torch.tensor([10.0, 20.0])).tolist())
print("  reshape:", torch.arange(6).reshape(2, 3).tolist())

print("\n=== autograd ===")
x = torch.tensor(2.0, requires_grad=True)
y = x ** 3 + 2 * x
y.backward()
print("  y = x^3 + 2x, x=2 → dy/dx =", float(x.grad))
print("  grad_fn:", y.grad_fn)

print("\n=== 경사 누적 ===")
x.grad.zero_()
(x ** 2).backward()
(x ** 2).backward()
print("  두 번 backward 후 grad:", float(x.grad), "(2x + 2x = 8)")
x.grad.zero_()
print("  zero_() 후:", float(x.grad))

print("\n=== no_grad / detach ===")
with torch.no_grad():
    z = x * 3
print("  no_grad 안의 결과 requires_grad:", z.requires_grad)
d = (x * 3).detach()
print("  detach 후 requires_grad:", d.requires_grad, " grad_fn:", d.grad_fn)

print("\n=== 선형 회귀 학습 ===")
torch.manual_seed(0)
X = torch.randn(100, 1)
true_w, true_b = 3.0, -2.0
y_true = true_w * X + true_b + 0.1 * torch.randn(100, 1)
model = torch.nn.Linear(1, 1)
optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
loss_fn = torch.nn.MSELoss()
for epoch in range(100):
    optimizer.zero_grad()
    pred = model(X)
    loss = loss_fn(pred, y_true)
    loss.backward()
    optimizer.step()
    if epoch % 25 == 0 or epoch == 99:
        print(f"  에포크 {epoch + 1:3d}: loss {loss.item():.4f}")
print(f"  학습된 w: {model.weight.item():.3f}, b: {model.bias.item():.3f} (정답 3.0, -2.0)")
