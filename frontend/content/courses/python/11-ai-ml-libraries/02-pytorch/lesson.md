---
title: "PyTorch: 텐서·autograd·학습 루프"
summary: "텐서의 모양·dtype·브로드캐스팅과 autograd의 기울기 계산을 익히고, nn.Module과 손실·옵티마이저로 작은 회귀·분류 모델을 학습합니다. 평가 모드, 시드 고정, 저장까지 CPU에서 결정적으로 실습합니다."
duration: 70
level: 중급
tags: [python, pytorch, tensor, autograd, deep-learning, training]
requiresKey: false
objectives:
  - 텐서의 모양·dtype·브로드캐스팅을 읽고 연산 결과를 예측할 수 있다
  - requires_grad와 backward로 기울기를 계산하고 zero_grad의 필요성을 설명할 수 있다
  - nn.Module과 손실·옵티마이저로 학습 루프를 작성할 수 있다
  - train/eval 모드와 no_grad의 차이를 설명할 수 있다
  - 시드를 고정하고 state_dict로 모델을 저장·복원할 수 있다
---

## 왜 필요한가요?

scikit-learn은 표 데이터에 강하지만, 이미지·텍스트·복잡한 신경망을 직접 정의하기에는 추상화가 높습니다. PyTorch는 텐서 연산과 자동 미분을 제공해 모델 구조와 학습 절차를 코드로 표현합니다.

처음 PyTorch를 쓰면 텐서 모양 오류와 기울기 누적에 부딪힙니다. `backward()`를 호출했는데 기울기가 계속 쌓이고, `no_grad()` 없이 평가해서 메모리가 늘고, 시드를 고정하지 않아 실행마다 결과가 달라집니다. 학습 루프는 짧지만 순서가 중요합니다.

이 강의는 작은 CPU 모델로 다음을 익힙니다.

1. 텐서의 모양과 브로드캐스팅
2. autograd의 계산 그래프와 `backward`
3. `nn.Module`·손실·옵티마이저
4. 학습·평가 루프와 시드 고정
5. 저장과 재현성

예제는 모두 수 초 안에 끝나고, 고정 시드로 같은 결과를 냅니다.

## 핵심 개념 1: 텐서와 모양

텐서는 다차원 배열입니다. NumPy 배열과 비슷하지만 GPU 이동, 자동 미분, 신경망 연산을 지원합니다.

```python
import torch

a = torch.tensor([[1.0, 2.0], [3.0, 4.0]])
print(a.shape, a.dtype, a.device)      # torch.Size([2, 2]) torch.float32 cpu
print(a.T)                              # 전치
print(a.sum(dim=0))                     # 열 합계
print(a @ a)                            # 행렬 곱
```

- `shape`는 각 차원의 크기입니다. 신경망에서는 `(batch, features)`가 기본입니다.
- `dtype`은 `float32`가 기본입니다. 정수 인덱스는 `long`, 마스크는 `bool`을 씁니다.
- `device`는 CPU/GPU 위치입니다. 모델과 입력이 같은 device에 있어야 합니다.
- `a.T`는 2차원 전치입니다. 더 높은 차원은 `permute`로 차원 순서를 바꿉니다.
- `@`는 행렬 곱, `*`는 요소별 곱입니다.

### 브로드캐스팅

모양이 다른 텐서를 규칙에 따라 확장해 연산합니다.

```python
x = torch.ones(3, 4)
bias = torch.tensor([1.0, 2.0, 3.0, 4.0])
print((x + bias).shape)      # (3, 4), bias가 각 행에 더해짐
```

뒤쪽 차원부터 비교해 같거나 1이면 확장됩니다. `(3, 4)`와 `(4,)`는 가능하지만 `(3,)`과 `(4,)`는 맞지 않습니다. 모양 오류가 나면 `print(x.shape)`를 먼저 보고, `unsqueeze`·`view`·`reshape`로 차원을 맞춥니다.

### view와 reshape

- `view`는 메모리가 연속일 때만 모양을 바꿉니다.
- `reshape`는 필요하면 복사합니다.
- `unsqueeze(dim)`은 크기 1인 차원을 추가합니다.
- `squeeze(dim)`은 크기 1인 차원을 제거합니다.
- `permute`는 차원 순서를 바꿉니다. 이미지 `(C, H, W)`를 `(H, W, C)`로 바꿀 때 씁니다.

## 핵심 개념 2: autograd

`requires_grad=True`인 텐서에 연산을 하면 PyTorch가 계산 그래프를 만듭니다. `backward()`는 연쇄 법칙으로 각 텐서의 기울기를 계산합니다.

```python
x = torch.tensor(3.0, requires_grad=True)
y = x**2 + 2 * x + 1
y.backward()
print(x.grad)      # 2x + 2 = 8
```

- `y`는 스칼라여야 `backward()`를 바로 호출할 수 있습니다. 벡터면 `y.sum().backward()`처럼 스칼라로 만듭니다.
- `x.grad`에 기울기가 누적됩니다. 다음 학습 단계 전에 `optimizer.zero_grad()`나 `x.grad.zero_()`로 초기화합니다.
- `with torch.no_grad():` 블록은 그래프를 만들지 않아 평가·추론에서 메모리를 절약합니다.
- `detach()`는 그래프에서 떼어낸 텐서를 만듭니다. 로그·지표 계산에 씁니다.

```python
x = torch.tensor([1.0, 2.0, 3.0], requires_grad=True)
loss = (x**2).sum()
loss.backward()
print(x.grad)          # [2, 4, 6]
```

계산 그래프는 순전파 때 만들어지고, `backward()` 후 기본적으로 해제됩니다. 같은 그래프로 두 번 역전파하려면 `retain_graph=True`가 필요하지만, 대부분은 설계를 다시 봐야 한다는 신호입니다.

```mermaid
flowchart LR
    X["입력 x"] --> F["순전파<br/>예측"]
    F --> L["손실 계산"]
    L --> B["backward<br/>기울기"]
    B --> O["optimizer.step<br/>가중치 갱신"]
    O --> Z["zero_grad<br/>기울기 초기화"]
    Z --> F
```

학습 루프는 이 순서를 반복합니다. `zero_grad`를 빠뜨리면 이전 배치의 기울기가 더해져 업데이트가 커집니다.

## 핵심 개념 3: nn.Module

신경망은 `nn.Module`을 상속해 정의합니다. 레이어는 `__init__`에서 만들고, 데이터 흐름은 `forward`에 씁니다.

```python
from torch import nn

class TwoLayerNet(nn.Module):
    def __init__(self, in_features: int, hidden: int):
        super().__init__()
        self.fc1 = nn.Linear(in_features, hidden)
        self.act = nn.ReLU()
        self.fc2 = nn.Linear(hidden, 1)

    def forward(self, x):
        return self.fc2(self.act(self.fc1(x)))
```

- `super().__init__()`을 먼저 호출해야 레이어 등록이 됩니다.
- `nn.Linear`는 가중치와 편향을 파라미터로 등록합니다. `model.parameters()`로 옵티마이저에 넘깁니다.
- `forward`를 직접 호출하기보다 `model(x)`를 사용합니다. 훅·모드 전환이 정상 동작합니다.
- `nn.Sequential`은 단순한 순차 구조를 짧게 표현합니다.

```python
model = nn.Sequential(
    nn.Linear(2, 8),
    nn.ReLU(),
    nn.Linear(8, 1),
    nn.Sigmoid(),
)
```

### 손실과 옵티마이저

| 문제 | 출력 | 손실 |
|---|---|---|
| 회귀 | 실수 1개 이상 | `MSELoss`, `L1Loss`, `HuberLoss` |
| 이진 분류 | 확률 1개 | `BCELoss`, `BCEWithLogitsLoss` |
| 다중 분류 | 클래스별 로짓 | `CrossEntropyLoss` |

`BCEWithLogitsLoss`는 시그모이드와 BCE를 수치적으로 안정하게 합친 것입니다. 모델 마지막에 시그모이드를 두지 않고 이 손실을 쓰는 편이 좋습니다.

```python
import torch

model = nn.Linear(1, 1)
loss_fn = nn.MSELoss()
optimizer = torch.optim.SGD(model.parameters(), lr=0.05)

for epoch in range(100):
    optimizer.zero_grad()
    pred = model(x)
    loss = loss_fn(pred, y)
    loss.backward()
    optimizer.step()
```

- `lr`이 너무 크면 손실이 발산하고, 너무 작으면 수렴이 느립니다.
- SGD 외에 Adam, AdamW가 흔합니다. 작은 실험에서는 Adam이 빠르게 수렴하기도 합니다.
- 손실 곡선을 기록해 발산·정체를 확인합니다.

### 학습률과 스케줄러

학습률은 가장 중요한 하이퍼파라미터 중 하나입니다. 너무 크면 손실이 튀고, 너무 작으면 수렴이 느립니다. 처음에는 `1e-3` 부근에서 시작해 손실 곡선을 보고 조정합니다. `torch.optim.lr_scheduler.StepLR`이나 `CosineAnnealingLR`로 학습 중 학습률을 줄이면 후반부가 안정됩니다.

```python
scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=30, gamma=0.5)
for epoch in range(100):
    ...
    optimizer.step()
    scheduler.step()
```

스케줄러는 옵티마이저 갱신 후에 호출합니다. 에폭 단위인지 배치 단위인지 API에 따라 다르므로 문서를 확인합니다. 학습률을 바꾸면 다른 설정도 함께 달라질 수 있으므로 한 번에 하나씩 비교합니다.

## 핵심 개념 4: 학습·평가 루프

학습과 평가는 모드가 다릅니다.

```python
model.train()
for xb, yb in train_loader:
    optimizer.zero_grad()
    loss = loss_fn(model(xb), yb)
    loss.backward()
    optimizer.step()

model.eval()
correct = 0
total = 0
with torch.no_grad():
    for xb, yb in test_loader:
        pred = (model(xb) >= 0.5).float()
        correct += int((pred == yb).sum())
        total += yb.numel()
print(correct / total)
```

- `model.train()`은 Dropout·BatchNorm을 학습 모드로 바꿉니다.
- `model.eval()`은 추론 모드로 바꿉니다.
- `torch.no_grad()`는 평가에서 그래프 생성을 막습니다.
- 평가 지표는 배치별로 누적해 전체 평균을 냅니다.
- 평가 데이터로 가중치를 업데이트하지 않습니다.

### 배치와 DataLoader

큰 데이터는 미니배치로 나눕니다.

```python
from torch.utils.data import DataLoader, TensorDataset

dataset = TensorDataset(X, y)
loader = DataLoader(dataset, batch_size=32, shuffle=True, drop_last=False)
```

- `shuffle=True`는 학습에서만 씁니다. 평가는 순서를 고정합니다.
- 마지막 배치 크기가 작아도 손실 평균은 배치 크기로 나누므로 편향될 수 있습니다. 필요하면 `reduction="sum"`으로 누적 후 전체 샘플 수로 나눕니다.
- `num_workers`는 CPU 데이터 로딩 병렬화입니다. 작은 데이터에서는 0이 낫습니다.

### 다른 구조를 볼 때

이 강의는 완전 연결망만 다루지만, 같은 학습 루프가 다른 구조에도 적용됩니다.

- **합성곱 신경망(CNN)**: 이미지의 지역 패턴을 공유 가중치로 학습합니다. `nn.Conv2d`, `nn.MaxPool2d`를 쌓고 마지막에 `nn.Linear`로 분류합니다.
- **순환 신경망(RNN/LSTM)**: 순서 데이터를 다룹니다. 긴 의존성에는 한계가 있어 어텐션 기반 모델이 널리 쓰입니다.
- **트랜스포머**: 어텐션으로 토큰 간 관계를 학습합니다. 텍스트·이미지·멀티모달의 기반 구조입니다.
- **전이 학습**: 사전 학습된 모델의 가중치를 불러와 일부 레이어만 미세 조정합니다. 데이터가 적을 때 강력합니다.

구조가 달라도 `zero_grad → forward → loss → backward → step` 순서, train/eval 모드, 시드 고정, 검증 분리는 그대로입니다.

### CPU와 GPU

```python
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = model.to(device)
xb = xb.to(device)
```

- 모델과 입력이 같은 device에 있어야 합니다.
- GPU 메모리는 작습니다. 배치 크기를 줄이거나 gradient accumulation을 씁니다.
- CPU에서도 작은 모델은 충분히 빠릅니다. 이 강의의 예제는 CPU에서 수 초 안에 끝납니다.
- 학습과 추론의 device가 다르면 저장·로드 시 map_location을 지정합니다.

## 핵심 개념 5: 과적합과 일반화

훈련 손실이 계속 줄어도 검증 손실이 오르면 과적합입니다.

- 검증 세트를 따로 두고 에폭마다 평가합니다.
- Early stopping: 검증 손실이 일정 기간 개선되지 않으면 멈춥니다.
- Weight decay, Dropout, 데이터 증강을 사용합니다.
- 모델 크기와 학습률을 조정합니다.
- 데이터 누수(같은 사용자·시간대)를 확인합니다.

작은 데이터에서 검증 손실이 들쭉날쭉하면 배치 크기·학습률·시드를 바꿔 반복합니다. 한 번의 실행 결과로 결론을 내리지 않습니다.

## 핵심 개념 6: 재현성과 저장

```python
import torch, random, numpy as np

def set_seed(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True, warn_only=True)
```

- 시드를 고정해도 모든 GPU 연산이 완전히 결정적이지 않을 수 있습니다. `warn_only=True`로 경고를 확인합니다.
- 데이터 로더의 워커 시드도 고정합니다.
- 학습률·에폭·배치 크기·모델 구조를 설정 파일에 남깁니다.

모델 저장은 `state_dict`를 권장합니다.

```python
torch.save(model.state_dict(), "model.pt")

model2 = nn.Linear(1, 1)
model2.load_state_dict(torch.load("model.pt", weights_only=True))
model2.eval()
```

- `state_dict`는 파라미터 이름과 텐서만 저장합니다. 클래스 정의는 코드에 있어야 합니다.
- `weights_only=True`는 신뢰할 수 없는 파일의 임의 코드 실행 위험을 줄입니다.
- 옵티마이저 상태도 저장해야 학습을 재개할 수 있습니다.
- 모델 버전·입력 스키마·전처리·학습 데이터 버전을 함께 기록합니다.

▶ 오른쪽 IDE의 examples/02_linear_regression.py 를 실행해 보세요.

## 실무에서는

**작은 기준선부터 시작합니다.** 선형 모델·규칙 기반과 비교하고, 딥러닝이 정말 필요한지 확인합니다. 표 데이터에서는 gradient boosting이 더 나은 경우가 많습니다.

**모양을 먼저 확인합니다.** `print(x.shape)`와 `model` 구조를 보고, 배치 차원을 잃지 않았는지 확인합니다. 대부분의 오류는 모양과 dtype에서 시작합니다.

**손실 곡선을 봅니다.** 훈련·검증 손실을 함께 기록합니다. 발산하면 학습률을 낮추고, 정체하면 모델·특성·데이터를 점검합니다.

**평가를 재현합니다.** 시드, 데이터 분할, 전처리, 라이브러리 버전을 고정합니다. 같은 실험을 두 번 돌려 결과가 같은지 확인합니다.

**배포를 고려합니다.** CPU/GPU, 배치 추론, 모델 크기, 지연 시간을 측정합니다. `torch.no_grad()`와 `eval()`을 빠뜨리면 메모리와 속도가 나빠집니다.

**흔한 실수**를 정리합니다.

- `optimizer.zero_grad()`를 빠뜨립니다.
- 평가에서 `no_grad()`를 쓰지 않습니다.
- `model.eval()`을 호출하지 않습니다.
- 입력과 모델의 device·dtype이 다릅니다.
- `BCELoss` 앞에 시그모이드를 중복 적용합니다.
- 시드를 고정하지 않아 결과를 비교할 수 없습니다.
- 테스트 데이터로 하이퍼파라미터를 고릅니다.
- `state_dict` 대신 전체 모델을 pickle로 저장합니다.

## 정리

- 텐서는 모양·dtype·device를 항상 확인하고, 브로드캐스팅 규칙을 이해합니다.
- autograd는 순전파 그래프를 만들고 `backward()`로 기울기를 계산합니다. 갱신 전에 기울기를 초기화합니다.
- `nn.Module`로 레이어와 forward를 정의하고, 손실·옵티마이저로 학습 루프를 만듭니다.
- 평가는 `eval()`과 `no_grad()`로 분리하고, 검증 손실로 과적합을 봅니다.
- 시드를 고정하고 `state_dict`·설정·버전을 함께 저장해 재현합니다.

## 다음 강의 예고

다음 강의 [LLM SDK](/courses/python/11-ai-ml-libraries/03-llm-sdks)에서는 Anthropic·OpenAI SDK의 메시지 형식, 스트리밍, 도구 호출, 구조화 출력을 다룹니다. 실행 예제는 `hublab`의 결정적 Mock으로 네트워크 없이 동작합니다.

## 더 읽을거리

- [PyTorch 튜토리얼](https://pytorch.org/tutorials/)
- [PyTorch — Autograd mechanics](https://pytorch.org/docs/stable/notes/autograd.html)
- [PyTorch — nn.Module](https://pytorch.org/docs/stable/generated/torch.nn.Module.html)
- [PyTorch — Reproducibility](https://pytorch.org/docs/stable/notes/randomness.html)
- [PyTorch — Save and Load Models](https://pytorch.org/tutorials/beginner/saving_loading_models.html)
