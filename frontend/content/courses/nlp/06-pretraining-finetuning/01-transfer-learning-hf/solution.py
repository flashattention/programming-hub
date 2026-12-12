"""실습: 전이 학습의 동결·헤드 교체·파인튜닝 (TODO를 채우세요)

구현할 함수
1. freeze_encoder(model) -> None
   - model.encoder 의 모든 파라미터 requires_grad=False.
2. unfreeze_encoder(model) -> None
   - model.encoder 의 모든 파라미터 requires_grad=True.
3. trainable_parameter_count(model) -> int
   - requires_grad=True 인 파라미터의 원소 수 합.
4. replace_classifier(model, num_labels) -> nn.Linear
   - model.classifier 를 같은 입력 차원, num_labels 출력의 새 Linear 로 교체하고 반환.
5. finetune(model, X, y, epochs=150, lr=1e-2) -> list[float]
   - 학습 가능한 파라미터만 Adam 으로 최적화.
   - 매 에포크 CrossEntropy 손실을 기록해 float 리스트로 반환.
   - model.train() 으로 두고 학습합니다.
"""

import torch
import torch.nn as nn


class TinyEncoder(nn.Module):
    def __init__(self, d_in=8, d=16):
        super().__init__()
        self.fc1 = nn.Linear(d_in, d)
        self.fc2 = nn.Linear(d, d)

    def forward(self, x):
        return torch.relu(self.fc2(torch.relu(self.fc1(x))))


class TinyClassifier(nn.Module):
    def __init__(self, d_in=8, n_labels=3):
        super().__init__()
        self.encoder = TinyEncoder(d_in)
        self.classifier = nn.Linear(16, n_labels)

    def forward(self, x):
        return self.classifier(self.encoder(x))


def freeze_encoder(model):
    for p in model.encoder.parameters():
        p.requires_grad = False


def unfreeze_encoder(model):
    for p in model.encoder.parameters():
        p.requires_grad = True


def trainable_parameter_count(model):
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def replace_classifier(model, num_labels):
    d_in = model.classifier.in_features
    model.classifier = nn.Linear(d_in, num_labels)
    return model.classifier


def finetune(model, X, y, epochs=150, lr=1e-2):
    model.train()
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.Adam(params, lr=lr)
    crit = nn.CrossEntropyLoss()
    losses = []
    for _ in range(epochs):
        loss = crit(model(X), y)
        opt.zero_grad()
        loss.backward()
        opt.step()
        losses.append(float(loss.detach()))
    return losses


if __name__ == "__main__":
    torch.manual_seed(0)
    m = TinyClassifier(n_labels=3)
    freeze_encoder(m)
    print("학습 가능:", trainable_parameter_count(m), "/", sum(p.numel() for p in m.parameters()))
    print("새 헤드:", replace_classifier(m, 5))

# ------------------------------------------------------------------ 자가 채점
def make_data(n, seed=0):
    g = torch.Generator().manual_seed(seed)
    centers = torch.tensor([[2.0, 0, 0, 0, 0, 0, 0, 0],
                            [-2.0, 0, 0, 0, 0, 0, 0, 0],
                            [0, 2.0, 0, 0, 0, 0, 0, 0],
                            [0, -2.0, 0, 0, 0, 0, 0, 0]])
    y = torch.randint(0, 4, (n,), generator=g)
    X = centers[y] + 0.3 * torch.randn(n, 8, generator=g)
    return X, y


torch.manual_seed(0)
_model = TinyClassifier(n_labels=4)
_all = sum(p.numel() for p in _model.parameters())
_head = sum(p.numel() for p in _model.classifier.parameters())
assert trainable_parameter_count(_model) == _all, "trainable_parameter_count: 초기에는 모두 학습 가능"

freeze_encoder(_model)
assert all(not p.requires_grad for p in _model.encoder.parameters()), \
    "freeze_encoder: encoder 의 모든 파라미터를 동결하세요"
assert trainable_parameter_count(_model) == _head, \
    f"trainable_parameter_count: 동결 후 헤드({_head})만 남아야 합니다. 현재 {trainable_parameter_count(_model)}"

unfreeze_encoder(_model)
assert all(p.requires_grad for p in _model.encoder.parameters()), \
    "unfreeze_encoder: encoder 파라미터를 다시 학습 가능하게 하세요"
assert trainable_parameter_count(_model) == _all, "unfreeze_encoder: 전체가 학습 가능해야 합니다"

_old = _model.classifier
_new = replace_classifier(_model, 7)
assert isinstance(_new, nn.Linear), "replace_classifier: nn.Linear 를 반환하세요"
assert _new is _model.classifier, "replace_classifier: model.classifier 를 새 헤드로 교체하세요"
assert _new.out_features == 7 and _new.in_features == _old.in_features, \
    "replace_classifier: 입력 차원은 유지하고 출력만 num_labels 로 바꾸세요"
assert all(_new.weight is not p for p in _old.parameters()), "replace_classifier: 기존 헤드를 재사용하지 마세요"

Xtr, ytr = make_data(160, seed=1)
Xte, yte = make_data(80, seed=2)
torch.manual_seed(0)
_frozen = TinyClassifier(n_labels=4)
replace_classifier(_frozen, 4)
freeze_encoder(_frozen)
_before = [p.detach().clone() for p in _frozen.encoder.parameters()]
_losses = finetune(_frozen, Xtr, ytr, epochs=150, lr=1e-2)
assert len(_losses) == 150, "finetune: 에포크마다 손실을 기록하세요"
assert _losses[-1] < _losses[0] * 0.5, \
    f"finetune: 손실이 충분히 줄지 않았습니다({_losses[0]:.3f} → {_losses[-1]:.3f})"
assert all(torch.equal(a, b) for a, b in zip(_before, _frozen.encoder.parameters())), \
    "finetune: 동결된 인코더의 가중치는 변하면 안 됩니다"
with torch.no_grad():
    _acc = float((_frozen(Xte).argmax(1) == yte).float().mean())
assert _acc > 0.8, f"finetune: 동결 헤드 학습의 정확도가 0.8 을 넘어야 합니다. 현재 {_acc:.3f}"

unfreeze_encoder(_frozen)
_before2 = [p.detach().clone() for p in _frozen.encoder.parameters()]
finetune(_frozen, Xtr, ytr, epochs=20, lr=1e-2)
assert any(not torch.equal(a, b) for a, b in zip(_before2, _frozen.encoder.parameters())), \
    "finetune: 동결을 해제하면 인코더도 갱신되어야 합니다"

print("✅ 모든 테스트 통과!")
