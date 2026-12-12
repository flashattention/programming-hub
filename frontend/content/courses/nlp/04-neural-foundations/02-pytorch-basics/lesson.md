---
title: "PyTorch 기초"
summary: "numpy로 손으로 쓰던 역전파를 PyTorch의 autograd로 대체합니다. 텐서와 브로드캐스팅, 계산 그래프, nn.Module, 옵티마이저, 학습 루프를 순서대로 익히고, 임베딩 층을 사용한 텍스트 분류기를 CPU에서 직접 학습시킵니다."
duration: 55
level: 중급
tags: [nlp, pytorch, autograd, nn.Module, 임베딩, 학습루프]
requiresKey: false
objectives:
  - 텐서의 모양·자료형·장치를 다루고 numpy 배열과 상호 변환할 수 있다
  - autograd의 계산 그래프와 backward, grad 누적, no_grad의 역할을 설명할 수 있다
  - nn.Module로 모델을 정의하고 손실·옵티마이저·학습 루프를 작성할 수 있다
  - nn.Embedding과 EmbeddingBag으로 텍스트를 분류하는 모델을 학습시킬 수 있다
  - 학습 모드와 평가 모드, zero_grad, 재현성 같은 실무 함정을 피할 수 있다
---

## 왜 필요한가요?

앞 강의에서 2층 MLP의 역전파를 numpy로 직접 구현했습니다. 30줄 남짓이었지만, 층이 늘고 활성화가 바뀌고 손실 함수가 복잡해지면 미분을 손으로 쓰는 일은 금세 한계에 부딪힙니다. 층 하나를 추가할 때마다 연쇄 법칙을 다시 유도하고, 행렬 모양을 맞추고, 수치 미분으로 검증해야 합니다.

**PyTorch**는 이 계산을 자동으로 해 줍니다. 순전파 코드를 그대로 쓰면 계산 그래프가 만들어지고, `loss.backward()` 한 번으로 모든 파라미터의 경사가 채워집니다. 연구와 실무에서 가장 널리 쓰이는 프레임워크 중 하나이고, 이 코스 뒤의 RNN·트랜스포머·미니 GPT도 모두 PyTorch로 구현합니다.

하지만 자동 미분이 **모든 실수를 없애 주지는 않습니다.** 모양을 잘못 맞추면 조용히 브로드캐스팅되어 엉뚱한 계산이 되고, `zero_grad()`를 빼먹으면 경사가 누적되어 학습이 망가집니다. `model.eval()`을 빼먹으면 드롭아웃이 평가에도 켜져 있습니다. 이 강의는 "PyTorch 사용법"과 함께 **왜 그렇게 쓰는지**를 익히는 데 초점을 둡니다. 샌드박스는 CPU만 사용하므로 모든 예제는 작은 모델과 작은 데이터로 몇 초 안에 끝납니다.

## 핵심 개념 1: 텐서

### 텐서는 다차원 배열

**텐서(tensor)** 는 PyTorch의 기본 자료 구조입니다. numpy 배열과 거의 같은 연산을 제공하고, 추가로 GPU 이동과 자동 미분을 지원합니다.

```python
import torch

a = torch.tensor([[1.0, 2.0], [3.0, 4.0]])
print(a.shape, a.dtype, a.device)       # torch.Size([2, 2]) torch.float32 cpu
b = torch.zeros(2, 3)
c = torch.ones_like(b)
d = torch.arange(6).reshape(2, 3)
e = torch.randn(2, 3, generator=torch.Generator().manual_seed(0))
```

- **shape**: 각 축의 크기. 텍스트에서는 (배치, 시퀀스 길이, 차원)이 자주 나옵니다.
- **dtype**: `float32`가 기본. 정수 인덱스는 `long`(int64)을 씁니다.
- **device**: `cpu` 또는 `cuda`. 모델과 입력이 같은 장치에 있어야 합니다.

### 모양 바꾸기와 브로드캐스팅

```python
x = torch.arange(6.0)          # (6,)
x.view(2, 3)                   # (2,3), 메모리가 연속일 때
x.reshape(3, 2)                # (3,2), 필요하면 복사
x.unsqueeze(0)                 # (1,6)
x[:, None]                     # (6,1)
```

`view`는 메모리 레이아웃을 바꾸지 않고 모양만 바꾸고, `reshape`는 필요하면 복사합니다. `permute`·`transpose`는 축 순서를 바꿉니다. 전치 후 `view`를 쓰면 메모리가 연속이 아니어서 오류가 날 수 있으므로 `reshape`나 `.contiguous()`를 씁니다.

**브로드캐스팅(broadcasting)** 은 크기가 1인 축을 자동으로 늘려 연산합니다. (N,1)과 (1,C)를 더하면 (N,C)가 됩니다. 편리하지만 의도하지 않은 축이 늘어나면 버그를 숨깁니다. 모양이 애매하면 `print(x.shape)`를 습관처럼 찍으세요.

### numpy와의 상호 변환

```python
arr = x.numpy()                # 텐서 → 넘파이 (CPU, 공유 메모리)
t = torch.from_numpy(arr)      # 넘파이 → 텐서 (복사 없음)
t2 = torch.tensor(arr)         # 복사
```

공유 메모리이므로 한쪽을 수정하면 다른 쪽도 바뀝니다. 데이터 전처리는 numpy로 하고, 모델 입력 직전에 텐서로 바꾸는 흐름이 흔합니다.

## 핵심 개념 2: autograd

### 계산 그래프

`requires_grad=True`인 텐서로 연산을 하면 PyTorch가 연산 그래프를 기록합니다.

```python
x = torch.tensor(2.0, requires_grad=True)
y = x ** 3 + 2 * x
y.backward()
print(x.grad)                  # 3x² + 2 = 14
```

`y.backward()`는 y에서 출발해 그래프를 거꾸로 따라가며 연쇄 법칙을 적용합니다. 중간 텐서의 `.grad_fn`에 어떤 연산이 있었는지 기록되어 있습니다.

```python
print(y.grad_fn)               # AddBackward...
print(y.is_leaf, x.is_leaf)    # False True
```

`x`는 사용자가 만든 **리프 텐서(leaf tensor)** 이고, `y`는 연산 결과입니다. 경사는 리프에만 채워집니다. 모델의 파라미터는 모두 리프입니다.

### 경사는 누적된다

```python
x.grad.zero_()
y = (x ** 2).sum()
y.backward()
y.backward()                   # 두 번째 호출: 경사가 더해진다
print(x.grad)                  # 2x + 2x = 4x
```

PyTorch는 `backward()`를 호출할 때마다 경사를 **더합니다.** 그래서 학습 루프에서 `optimizer.zero_grad()`로 매번 초기화해야 합니다. 이것을 빼먹으면 경사가 계속 쌓여 학습이 발산합니다. 가장 흔한 실수 중 하나입니다.

### 그래프를 끊는 방법

- `with torch.no_grad():` : 블록 안의 연산을 그래프에 기록하지 않습니다. 평가·추론에서 메모리와 시간을 아낍니다.
- `.detach()` : 텐서를 그래프에서 떼어 냅니다. 로그·지표 계산에 씁니다.
- `.item()` : 스칼라 텐서를 파이썬 숫자로 꺼냅니다. 학습 루프에서 손실을 기록할 때 씁니다.

```python
with torch.no_grad():
    pred = model(X_val)
    acc = (pred.argmax(1) == y_val).float().mean().item()
```

▶ 오른쪽 IDE의 `examples/01_tensors_autograd.py` 를 실행해 보세요. 텐서 연산, 자동 미분, 경사 누적, no_grad, 간단한 선형 회귀 학습을 출력합니다.

## 핵심 개념 3: nn.Module

### 모델 정의

`nn.Module`을 상속해 층을 등록하면 파라미터를 자동으로 추적합니다.

```python
import torch.nn as nn

class MLP(nn.Module):
    def __init__(self, n_in, n_hidden, n_out):
        super().__init__()
        self.fc1 = nn.Linear(n_in, n_hidden)
        self.act = nn.ReLU()
        self.fc2 = nn.Linear(n_hidden, n_out)

    def forward(self, x):
        return self.fc2(self.act(self.fc1(x)))
```

- `nn.Linear(in, out)`은 W(in,out)와 b(out)을 가진 층입니다. 입력의 마지막 축이 in과 맞아야 합니다.
- `forward`에 순전파를 씁니다. `model(x)`를 호출하면 `forward`가 실행됩니다.
- `model.parameters()`로 모든 학습 가능한 파라미터를 얻습니다.
- `model.state_dict()`로 이름→텐서 사전을 얻어 저장·로드합니다.

### 손실 함수

- **분류**: `nn.CrossEntropyLoss()`. 입력은 (N,C) 로짓, 정답은 (N,) 정수 라벨입니다. 내부에 소프트맥스가 포함되어 있으므로 모델 출력에 softmax를 또 적용하면 안 됩니다.
- **회귀**: `nn.MSELoss()`.
- **이진 분류**: `nn.BCEWithLogitsLoss()`. 시그모이드를 모델에 넣지 말고 로짓을 넣습니다.

```python
criterion = nn.CrossEntropyLoss()
logits = model(x)                 # (N,C) — softmax 없음
loss = criterion(logits, y)       # y: (N,) long
```

### 임베딩 층

텍스트의 토큰 번호를 벡터로 바꾸는 층이 `nn.Embedding`입니다.

```python
emb = nn.Embedding(num_embeddings=1000, embedding_dim=64, padding_idx=0)
vecs = emb(token_ids)             # (N, L) → (N, L, 64)
```

`padding_idx`는 패딩 토큰의 벡터를 0으로 고정하고 경사를 주지 않습니다. 문장을 고정 길이로 패딩할 때 필요합니다.

문장 전체를 하나의 벡터로 요약할 때는 `nn.EmbeddingBag`이 편리합니다.

```python
bag = nn.EmbeddingBag(num_embeddings=1000, embedding_dim=64, mode="mean")
vec = bag(flat_ids, offsets)      # 문장별 평균 임베딩 (N, 64)
```

`flat_ids`는 모든 문장의 토큰을 이어 붙인 1차원 텐서이고, `offsets`는 각 문장이 시작하는 위치입니다. 패딩이 필요 없고 평균 풀링을 한 번에 계산합니다. 단어 가방이므로 어순은 버립니다.

## 핵심 개념 4: 학습 루프

### 옵티마이저

```python
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
# 또는 torch.optim.SGD(model.parameters(), lr=0.1, momentum=0.9)
```

SGD는 기본적이고 해석이 쉽고, Adam은 파라미터별 학습률을 조정해 초기 설정에 덜 민감합니다. 작은 실험이면 Adam으로 시작하고, 재현성과 세밀한 제어가 중요하면 SGD를 검토합니다.

### 표준 학습 루프

```python
for epoch in range(epochs):
    model.train()
    for xb, yb in loader:
        optimizer.zero_grad()
        logits = model(xb)
        loss = criterion(logits, yb)
        loss.backward()
        optimizer.step()

    model.eval()
    with torch.no_grad():
        val_loss = ...
```

순서가 중요합니다. **zero_grad → forward → loss → backward → step**입니다. `zero_grad()`를 step 뒤에 두는 구현도 있지만, 루프 첫 반복 전에 한 번 더 초기화해야 안전합니다.

```mermaid
flowchart LR
    A["optimizer.zero_grad()"] --> B["logits = model(xb)"]
    B --> C["loss = criterion(logits, yb)"]
    C --> D["loss.backward()"]
    D --> E["optimizer.step()"]
    E --> A
```

| 구성 요소 | 역할 |
|---|---|
| `nn.Module` | 층과 파라미터를 등록하고 `forward`를 정의 |
| `Dataset` | 예제 하나를 꺼내는 방법을 정의 |
| `DataLoader` | 배치·셔플·병렬 로딩을 담당 |
| `criterion` | 손실 계산 (분류는 `CrossEntropyLoss`) |
| `optimizer` | 경사를 파라미터에 적용 (`SGD`, `Adam`) |

### Dataset과 DataLoader

```python
from torch.utils.data import Dataset, DataLoader

class TicketDataset(Dataset):
    def __init__(self, X, y):
        self.X, self.y = X, y
    def __len__(self):
        return len(self.y)
    def __getitem__(self, i):
        return self.X[i], self.y[i]

loader = DataLoader(TicketDataset(X, y), batch_size=32, shuffle=True)
```

`shuffle=True`는 학습에서만 씁니다. 검증·테스트는 순서를 고정해 재현성을 지킵니다. `num_workers`는 CPU 샌드박스에서 0으로 두는 편이 안전합니다.

### 재현성

```python
torch.manual_seed(0)
np.random.seed(0)
```

CPU에서는 대부분 재현되지만, 일부 연산과 멀티스레드는 완전 결정적이지 않을 수 있습니다. 데이터 순서, 초기화, 라이브러리 버전을 함께 기록합니다.

> [!WARNING]
> `model.eval()`과 `torch.no_grad()`는 다른 일을 합니다. `eval()`은 드롭아웃·배치 정규화 같은 층의 동작을 평가 모드로 바꾸고, `no_grad()`는 계산 그래프 기록을 끕니다. 평가에서는 **둘 다** 필요합니다. `eval()`만 쓰면 메모리를 낭비하고, `no_grad()`만 쓰면 드롭아웃이 계속 켜져 점수가 흔들립니다.

## 핵심 개념 5: 텍스트 분류기 만들기

고객 문의를 배송·환불·결제로 분류하는 모델을 만듭니다. 입력은 토큰 번호의 가방입니다.

```python
class TicketClassifier(nn.Module):
    def __init__(self, vocab_size, dim, n_classes):
        super().__init__()
        self.embed = nn.EmbeddingBag(vocab_size, dim, mode="mean")
        self.fc = nn.Linear(dim, n_classes)

    def forward(self, flat_ids, offsets):
        return self.fc(self.embed(flat_ids, offsets))
```

학습은 앞의 표준 루프와 같습니다. 예제는 3개 클래스의 합성 문의 300건을 사용하고, 240건으로 학습해 60건에서 평가합니다. CPU에서 1초 안에 끝납니다.

```text
에포크 1  학습 손실 1.098  검증 정확도 0.35
에포크 20 학습 손실 0.021  검증 정확도 1.00
```

검증 정확도가 1.0이 나오는 것은 데이터가 쉽고 작기 때문입니다. 실제 데이터에서는 과적합과 라벨 노이즈 때문에 이렇게 깔끔하지 않습니다. **작은 데이터로 일부러 과적합시켜 보는 것**은 모델과 학습 루프가 제대로 동작하는지 확인하는 좋은 방법입니다. 손실이 0에 가까워지지 않으면 구현에 문제가 있을 가능성이 큽니다.

▶ 오른쪽 IDE의 `examples/02_train_mlp_torch.py` 를 실행해 보세요. nn.Module MLP, 옵티마이저, 학습·평가 루프, 경사 확인을 출력합니다.

▶ 오른쪽 IDE의 `examples/03_embedding_classifier.py` 를 실행해 보세요. EmbeddingBag 텍스트 분류기를 학습하고, 검증 정확도와 예시 예측을 출력합니다.

### 저장과 로드

```python
torch.save(model.state_dict(), "model.pt")
model.load_state_dict(torch.load("model.pt", map_location="cpu"))
model.eval()
```

`state_dict`를 저장하는 것이 일반적입니다. 모델 클래스 정의가 바뀌면 키가 맞지 않으므로, 코드와 함께 버전을 관리합니다. 전체 모델을 pickle로 저장하는 방식은 클래스 경로에 의존해 깨지기 쉽습니다.

## 실무에서는

**모양을 먼저 확인합니다.** `Linear`는 마지막 축만 보므로, (N,L,D)를 그대로 넣으면 (N,L,C)가 나옵니다. 문장 분류라면 풀링이나 `[:, -1]`로 (N,D)를 만들어야 합니다. `EmbeddingBag`은 flat ids와 offsets의 규약을 정확히 지켜야 합니다.

**작은 배치로 과적합 테스트.** 데이터 10~20개만 골라 학습해 손실이 거의 0이 되는지 봅니다. 안 되면 모델·손실·라벨·옵티마이저 중 하나가 틀렸습니다. 전체 데이터를 붙이기 전에 이 검사를 하세요.

**학습률과 스케줄.** Adam 1e-3에서 시작하고, 손실이 진동하면 낮춥니다. `StepLR`, `CosineAnnealingLR` 같은 스케줄은 후반부를 안정시킵니다. 학습률을 바꿀 때는 다른 변수를 고정합니다.

**평가 지표를 정확히.** `CrossEntropyLoss`는 로짓을 받습니다. 평가에서 `softmax`를 적용한 뒤 다시 손실에 넣으면 이중 변환이 됩니다. 정확도는 `argmax`로, 확률이 필요하면 `softmax`를 별도로 적용합니다.

**장치와 dtype.** CPU 예제를 GPU로 옮길 때는 `model.to(device)`, 입력 `.to(device)`를 함께 해야 합니다. `float64` 텐서를 `float32` 모델에 넣으면 오류가 납니다. `torch.set_default_dtype`을 함부로 바꾸지 않습니다.

**버전 고정.** PyTorch는 API가 빠르게 바뀝니다. `requirements`에 버전을 고정하고, 모델 저장 파일과 학습 코드 버전을 함께 관리합니다. 이 코스의 샌드박스는 PyTorch 2.x CPU 환경입니다.

## 정리

- 텐서는 shape·dtype·device를 가지며 numpy와 상호 변환됩니다. 브로드캐스팅은 편리하지만 모양 버그를 숨길 수 있습니다.
- autograd는 순전파 연산을 그래프로 기록하고 `backward()`로 경사를 계산합니다. 경사는 누적되므로 `zero_grad()`가 필수입니다.
- `nn.Module`에 층을 등록하면 파라미터 추적과 `state_dict` 저장이 자동입니다. 분류 손실 `CrossEntropyLoss`는 로짓을 받습니다.
- 학습 루프는 zero_grad → forward → loss → backward → step 순서입니다. 평가는 `eval()`과 `no_grad()`를 함께 씁니다.
- `nn.Embedding`은 토큰을 벡터로, `EmbeddingBag`은 문장의 평균 임베딩을 계산합니다. 어순은 버리므로 순서 모델링은 다음 강의에서 다룹니다.

실습 과제에서는 `TicketClassifier`(EmbeddingBag + Linear), `train_epoch`, `evaluate`를 구현합니다. 채점은 출력 모양, 손실 감소, 검증 정확도, 경사 존재, 평가 모드에서 결과 불변성을 확인합니다.

## 다음 강의 예고

다음 강의 [RNN·LSTM·GRU](/courses/nlp/04-neural-foundations/03-rnn-lstm)에서는 순서를 다루는 순환 신경망으로 넘어갑니다. 같은 파라미터를 시간축으로 공유하는 구조, 기울기 소실, 게이트가 그것을 어떻게 완화하는지 numpy와 PyTorch로 확인하고 문자 단위 언어 모델을 학습시킵니다.

## 더 읽을거리

- PyTorch 공식 튜토리얼의 "Learn the Basics"와 "Tensors", "Autograd" 장.
- Paszke 외, "PyTorch: An Imperative Style, High-Performance Deep Learning Library", NeurIPS 2019. 설계 철학을 설명합니다.
- PyTorch 문서의 `nn.EmbeddingBag`, `CrossEntropyLoss`, `optim` 페이지.
- Zhang 외, *Dive into Deep Learning*의 PyTorch 장. 학습 루프와 데이터 파이프라인을 체계적으로 다룹니다.
