"""예제 1: 텐서 모양·브로드캐스팅·autograd 기초"""

import torch

x = torch.tensor([[1.0, 2.0], [3.0, 4.0]])
print("shape:", x.shape, "dtype:", x.dtype, "device:", x.device)
print("전치:\n", x.T)
print("열 합계:", x.sum(dim=0))
print("행렬 곱:\n", x @ x)

# 브로드캐스팅: (2, 3) + (3,) -> (2, 3)
a = torch.ones(2, 3)
b = torch.tensor([10.0, 20.0, 30.0])
print("브로드캐스팅:\n", a + b)

# f(x) = x^3 + 2x, f'(x) = 3x^2 + 2
t = torch.tensor(2.0, requires_grad=True)
y = t**3 + 2 * t
y.backward()
print("y:", float(y), "grad:", float(t.grad), "기대값:", 3 * 2.0**2 + 2)

# 여러 값에 대한 기울기: sum(x^2)의 미분은 2x
v = torch.tensor([1.0, 2.0, 3.0], requires_grad=True)
(v**2).sum().backward()
print("벡터 기울기:", v.grad.tolist())

# no_grad 안에서는 그래프를 만들지 않는다.
with torch.no_grad():
    z = t * 2
print("no_grad requires_grad:", z.requires_grad)
