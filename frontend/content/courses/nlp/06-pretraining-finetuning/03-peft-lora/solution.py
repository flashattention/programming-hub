"""실습: LoRALinear 직접 구현 (TODO를 채우세요)

구현할 것
1. LoRALinear.__init__(base, r=8, alpha=16, dropout=0.0)
   - base 의 모든 파라미터를 동결합니다.
   - A: (r, in_features) 무작위 * 0.01, B: (out_features, r) 0.
   - scale = alpha / r, dropout 층을 만듭니다.
2. LoRALinear.forward(x)
   - base(x) + scale * (dropout(x) @ A.T @ B.T)
3. LoRALinear.merge()
   - no_grad 안에서 base.weight += scale * (B @ A), 그 뒤 B 를 0으로.
4. lora_parameter_count(layer) -> int
   - A 와 B 의 원소 수 합 (기본 가중치는 제외).
"""

import torch
import torch.nn as nn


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


def lora_parameter_count(layer):
    return layer.A.numel() + layer.B.numel()


if __name__ == "__main__":
    base = nn.Linear(16, 8)
    layer = LoRALinear(base, r=4, alpha=8)
    x = torch.randn(2, 16)
    print("출력:", tuple(layer(x).shape), "LoRA 파라미터:", lora_parameter_count(layer))

# ------------------------------------------------------------------ 자가 채점
torch.manual_seed(0)
_base = nn.Linear(16, 8, bias=False)
_W0 = _base.weight.detach().clone()
_layer = LoRALinear(_base, r=4, alpha=8)
_x = torch.randn(5, 16)

assert all(not p.requires_grad for p in _layer.base.parameters()), \
    "LoRALinear: 기본 Linear 의 파라미터를 동결하세요"
assert _layer.A.shape == (4, 16) and _layer.B.shape == (8, 4), "LoRALinear: A, B 모양을 확인하세요"
assert torch.allclose(_layer.B, torch.zeros_like(_layer.B)), \
    "LoRALinear: B 는 0으로 초기화해야 합니다"
assert _layer.A.abs().sum() > 0, "LoRALinear: A 는 무작위로 초기화하세요"
assert lora_parameter_count(_layer) == 4 * (16 + 8), \
    f"lora_parameter_count: r*(in+out) 입니다. 현재 {lora_parameter_count(_layer)}"

with torch.no_grad():
    _initial_diff = (_layer(_x) - _base(_x)).abs().max()
assert float(_initial_diff.detach()) < 1e-7, "forward: 초기에는 B=0 이므로 기본 모델과 같아야 합니다"
assert tuple(_layer(_x).shape) == (5, 8), "forward: 출력 모양은 (batch, out_features)"

# 저랭크 목표 함수를 학습
torch.manual_seed(1)
_Bt = torch.randn(8, 4)
_At = torch.randn(4, 16) * 0.3
_W_target = _base.weight.detach() + 0.5 * (_Bt @ _At)
_X = torch.randn(256, 16)
_y = _X @ _W_target.T
with torch.no_grad():
    _before = float(nn.functional.mse_loss(_layer(_X), _y))
_opt = torch.optim.Adam([p for p in _layer.parameters() if p.requires_grad], lr=0.05)
for _ in range(300):
    _loss = nn.functional.mse_loss(_layer(_X), _y)
    _opt.zero_grad()
    _loss.backward()
    _opt.step()
_layer.eval()
with torch.no_grad():
    _after = float(nn.functional.mse_loss(_layer(_X), _y))
assert _after < _before * 0.1, f"학습: MSE 가 충분히 줄지 않았습니다({_before:.3f} → {_after:.3f})"

with torch.no_grad():
    _out1 = _layer(_X).clone()
    _layer.merge()
    _out2 = _layer(_X)
assert torch.allclose(_out1, _out2, atol=1e-5), "merge: 병합 전후 출력이 같아야 합니다"
assert float(_layer.B.abs().sum().detach()) == 0.0, "merge: 병합 후 B 를 0으로 만드세요"
assert not torch.allclose(_base.weight, _W0), "merge: 기본 가중치에 LoRA 변화량을 더해야 합니다"
assert lora_parameter_count(_layer) == 4 * (16 + 8), "merge 후에도 LoRA 파라미터 수는 그대로"

print("✅ 모든 테스트 통과!")
