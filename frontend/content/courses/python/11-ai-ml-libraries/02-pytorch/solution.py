"""정답: PyTorch 학습 루프와 평가 함수"""

from __future__ import annotations

import torch
from torch import nn


def train_linear_regression(x: torch.Tensor, y: torch.Tensor, epochs: int = 100, lr: float = 0.05):
    torch.manual_seed(0)
    model = nn.Linear(1, 1)
    loss_fn = nn.MSELoss()
    optimizer = torch.optim.SGD(model.parameters(), lr=lr)

    losses: list[float] = []
    for _ in range(epochs):
        optimizer.zero_grad()
        pred = model(x)
        loss = loss_fn(pred, y)
        loss.backward()
        optimizer.step()
        losses.append(float(loss.item()))
    return model, losses


def train_classifier(x: torch.Tensor, y: torch.Tensor, epochs: int = 100, lr: float = 0.1):
    torch.manual_seed(0)
    model = nn.Sequential(
        nn.Linear(2, 8),
        nn.ReLU(),
        nn.Linear(8, 1),
        nn.Sigmoid(),
    )
    loss_fn = nn.BCELoss()
    optimizer = torch.optim.SGD(model.parameters(), lr=lr)

    losses: list[float] = []
    for _ in range(epochs):
        model.train()
        optimizer.zero_grad()
        output = model(x)
        loss = loss_fn(output, y)
        loss.backward()
        optimizer.step()
        losses.append(float(loss.item()))
    return model, losses


def binary_accuracy(model: nn.Module, x: torch.Tensor, y: torch.Tensor) -> float:
    model.eval()
    with torch.no_grad():
        proba = model(x)
        pred = (proba >= 0.5).float()
        return float((pred == y).float().mean())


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
