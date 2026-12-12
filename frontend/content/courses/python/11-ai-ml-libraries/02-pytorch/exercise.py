"""과제: PyTorch 학습 루프와 평가 함수를 완성하세요.

1) train_linear_regression(x, y, epochs=100, lr=0.05) -> (model, losses)
   - 시작 시 torch.manual_seed(0) 으로 초기화를 고정합니다.
   - nn.Linear(1, 1), nn.MSELoss(), torch.optim.SGD 를 사용합니다.
   - 매 에폭 zero_grad → forward → loss → backward → step 순서로 실행합니다.
   - losses 는 에폭별 loss.item() 을 담은 float 리스트입니다.

2) train_classifier(x, y, epochs=100, lr=0.1) -> (model, losses)
   - torch.manual_seed(0) 으로 초기화를 고정합니다.
   - nn.Sequential(nn.Linear(2, 8), nn.ReLU(), nn.Linear(8, 1), nn.Sigmoid())
   - nn.BCELoss(), torch.optim.SGD 를 사용합니다.
   - x 는 (n, 2) float32, y 는 (n, 1) float32 입니다.

3) binary_accuracy(model, x, y) -> float
   - model.eval() 과 torch.no_grad() 를 사용합니다.
   - 확률 >= 0.5 를 1로 보고 정확도를 float 로 반환합니다.

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import torch
from torch import nn


def train_linear_regression(x: torch.Tensor, y: torch.Tensor, epochs: int = 100, lr: float = 0.05):
    # TODO: 학습 루프를 구현하세요.
    return nn.Linear(1, 1), []


def train_classifier(x: torch.Tensor, y: torch.Tensor, epochs: int = 100, lr: float = 0.1):
    # TODO: 분류 모델과 학습 루프를 구현하세요.
    return nn.Sequential(nn.Linear(2, 1), nn.Sigmoid()), []


def binary_accuracy(model: nn.Module, x: torch.Tensor, y: torch.Tensor) -> float:
    # TODO: eval + no_grad 로 정확도를 계산하세요.
    return 0.0


if __name__ == "__main__":
    try:
        torch.manual_seed(1)
        x = torch.linspace(-2, 2, 100).unsqueeze(1)
        y = 3 * x + 2 + 0.1 * torch.randn_like(x)

        model, losses = train_linear_regression(x, y, epochs=100, lr=0.05)
        assert len(losses) == 100, f"losses 길이가 epochs와 다릅니다: {len(losses)}"
        assert losses[-1] < losses[0] * 0.01, (
            f"손실이 충분히 줄지 않았습니다: {losses[0]:.4f} -> {losses[-1]:.4f}"
        )
        assert abs(float(model.weight) - 3.0) < 0.2, f"weight가 다릅니다: {float(model.weight):.3f}"
        assert abs(float(model.bias) - 2.0) < 0.2, f"bias가 다릅니다: {float(model.bias):.3f}"

        from sklearn.datasets import make_blobs

        X_np, y_np = make_blobs(
            n_samples=300, centers=2, n_features=2, cluster_std=1.0, random_state=42
        )
        X = torch.tensor(X_np, dtype=torch.float32)
        Y = torch.tensor(y_np, dtype=torch.float32).unsqueeze(1)

        clf, clf_losses = train_classifier(X, Y, epochs=100, lr=0.1)
        assert len(clf_losses) == 100, "분류 손실 기록이 100개여야 합니다"
        assert clf_losses[-1] < clf_losses[0] * 0.2, (
            f"분류 손실이 충분히 줄지 않았습니다: {clf_losses[0]:.4f} -> {clf_losses[-1]:.4f}"
        )

        accuracy = binary_accuracy(clf, X, Y)
        assert accuracy >= 0.95, f"정확도가 너무 낮습니다: {accuracy:.3f}"
        assert clf.training is False, "평가 후 모델은 eval 모드여야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as exc:
        print(f"❌ 아직 통과하지 못했습니다: {exc}")
        raise SystemExit(1)
