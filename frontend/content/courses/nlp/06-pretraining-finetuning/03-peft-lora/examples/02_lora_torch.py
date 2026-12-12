"""LoRALinear를 학습하고 병합합니다.

- 기본 Linear 는 동결, A/B 만 학습
- 목표 함수는 기본 가중치 + 저랭크 변화량
- 학습 전후 MSE, 파라미터 수, 병합 전후 출력 일치 확인
"""

import torch
import torch.nn as nn

torch.manual_seed(0)


class LoRALinear(nn.Module):
    def __init__(self, base, r=8, alpha=16, dropout=0.0):
        super().__init__()
        self.base = base
        for p in self.base.parameters():
            p.requires_grad = False
        self.A = nn.Parameter(torch.randn(r, base.in_features) * 0.01)
        self.B = nn.Parameter(torch.zeros(base.out_features, r))
        self.scale = alpha / r
        self.drop = nn.Dropout(dropout)

    def forward(self, x):
        return self.base(x) + self.scale * (self.drop(x) @ self.A.T @ self.B.T)

    @torch.no_grad()
    def merge(self):
        self.base.weight += self.scale * (self.B @ self.A)
        self.B.zero_()


D_IN, D_OUT, R = 32, 24, 4
base = nn.Linear(D_IN, D_OUT, bias=False)
W0 = base.weight.detach().clone()
layer = LoRALinear(base, r=R, alpha=8)

# 목표: 기본 가중치에 저랭크 변화량을 더한 함수
B_true = torch.randn(D_OUT, R)
A_true = torch.randn(R, D_IN) * 0.3
W_target = base.weight.detach() + 0.5 * (B_true @ A_true)

X = torch.randn(256, D_IN)
y = X @ W_target.T

n_base = sum(p.numel() for p in base.parameters())
n_lora = sum(p.numel() for p in layer.parameters() if p.requires_grad)
print("기본 파라미터:", n_base, "LoRA 학습 파라미터:", n_lora)
print("기본 가중치 동결:", not base.weight.requires_grad)

with torch.no_grad():
    before = float(nn.functional.mse_loss(layer(X), y))

opt = torch.optim.Adam([p for p in layer.parameters() if p.requires_grad], lr=0.05)
for step in range(301):
    loss = nn.functional.mse_loss(layer(X), y)
    opt.zero_grad()
    loss.backward()
    opt.step()
    if step % 100 == 0:
        print(f"  스텝 {step:3d}: MSE {loss.item():.4f}")

layer.eval()
with torch.no_grad():
    after = float(nn.functional.mse_loss(layer(X), y))
    out_before_merge = layer(X).clone()
    layer.merge()
    out_after_merge = layer(X)

print(f"\n학습 전 MSE: {before:.4f} → 학습 후 {after:.4f}")
print("병합 전후 최대 차이:", float((out_before_merge - out_after_merge).abs().max()))
print("병합 후 LoRA B 가 0인가:", float(layer.B.abs().sum()) == 0.0)
print("병합 후 기본 가중치가 바뀌었는가:", not torch.allclose(base.weight, W0))
