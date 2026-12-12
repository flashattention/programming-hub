---
title: "RNN·LSTM·GRU"
summary: "순서가 있는 데이터를 다루는 순환 신경망을 numpy로 구현합니다. 은닉 상태를 시간축으로 공유하는 RNN의 순전파와 BPTT를 유도하고, 기울기 소실을 측정합니다. 이어서 LSTM의 게이트가 장기 기억을 어떻게 보존하는지 확인하고, 문자 단위 언어 모델을 학습시켜 텍스트를 생성합니다."
duration: 60
level: 고급
tags: [nlp, RNN, LSTM, GRU, BPTT, 언어모델, 기울기소실]
requiresKey: false
objectives:
  - RNN의 순환 구조와 시간축 파라미터 공유가 가변 길이 시퀀스를 어떻게 다루는지 설명할 수 있다
  - BPTT의 역전파식을 유도하고 numpy로 구현해 수치 미분으로 검증할 수 있다
  - 기울기 소실·폭발이 왜 생기는지 측정하고 gradient clipping으로 대응할 수 있다
  - LSTM의 망각·입력·출력 게이트와 셀 상태의 역할을 설명하고 구현할 수 있다
  - 문자 단위 언어 모델을 학습시켜 퍼플렉시티를 계산하고 텍스트를 생성할 수 있다
---

## 왜 필요한가요?

"배송이 늦어서 환불을 요청했습니다"와 "환불을 요청했지만 배송이 빨랐습니다"는 단어가 거의 같지만 뜻이 다릅니다. 앞 강의의 단어 가방과 MLP는 두 문장을 같은 입력으로 봅니다. 순서와 인과 관계가 사라지기 때문입니다. 품사 태깅처럼 앞 단어의 품사가 다음 단어의 품사를 결정하는 과제에서도 순서는 핵심입니다.

**순환 신경망(Recurrent Neural Network, RNN)** 은 문장을 한 토큰씩 읽으면서 **은닉 상태(hidden state)** 를 갱신합니다. 은닉 상태는 지금까지 읽은 내용의 요약이고, 다음 토큰을 처리할 때 다시 입력으로 들어갑니다. 같은 가중치를 모든 시점에서 공유하므로 문장 길이가 달라도 동작하고, 파라미터 수가 길이에 비례하지 않습니다. 번역·음성 인식·언어 모델의 오랜 표준이었고, 트랜스포머의 어텐션도 RNN의 한계를 극복하는 과정에서 나왔습니다.

이 강의에서는 RNN을 numpy로 직접 구현하고, **시간축 역전파(Backpropagation Through Time, BPTT)** 를 유도합니다. 이어서 RNN의 고질병인 **기울기 소실(vanishing gradient)** 을 측정하고, 게이트로 이를 완화하는 **LSTM(Long Short-Term Memory)** 을 만듭니다. 마지막으로 문자 단위 언어 모델을 학습시켜 실제로 글을 생성합니다. 샌드박스는 CPU이므로 작은 모델과 짧은 말뭉치로 몇 초 안에 끝냅니다.

## 핵심 개념 1: RNN의 순환 구조

### 순전파

시점 t의 입력 x_t, 이전 은닉 상태 h_{t-1}, 새 은닉 상태 h_t는 다음과 같습니다.

$$
h_t = \tanh\left(x_t W_x + h_{t-1} W_h + b_h\right)
$$

$$
y_t = h_t W_y + b_y
$$

- x_t: (D,) 입력 벡터. 언어 모델에서는 원-핫 또는 임베딩
- h_t: (H,) 은닉 상태
- W_x: (D,H), W_h: (H,H), b_h: (H,)
- W_y: (H,C), b_y: (C,), y_t: (C,) 로짓

문장 전체를 처리하면 H는 (T,H), Y는 (T,C)가 됩니다. **W_x, W_h, W_y는 모든 시점에서 같은 값**을 씁니다. 이것이 파라미터 공유이고, RNN이 가변 길이를 다루는 이유입니다.

```python
H = np.zeros((T, hidden))
h = h0.copy()
for t in range(T):
    h = np.tanh(X[t] @ Wx + h @ Wh + bh)
    H[t] = h
Y = H @ Wy + by
```

```mermaid
flowchart LR
    X0["x₀"] --> H0["h₀"]
    H0 --> Y0["y₀"]
    H0 --> H1["h₁"]
    X1["x₁"] --> H1
    H1 --> Y1["y₁"]
    H1 --> H2["h₂"]
    X2["x₂"] --> H2
    H2 --> Y2["y₂"]
```

같은 셀을 시간축으로 펼친 것을 **언롤(unroll)** 이라고 합니다. 학습할 때는 펼친 그래프에서 역전파하지만, 파라미터는 하나입니다.

### 은닉 상태의 의미

은닉 상태는 "지금까지 읽은 내용의 요약"입니다. 언어 모델에서 h_t는 다음 토큰을 예측하는 데 필요한 문맥을 담습니다. 하지만 고정 크기 벡터에 모든 과거를 압축해야 하므로, 긴 문장에서는 앞부분이 희미해집니다. 이것이 뒤에 나올 **병목(bottleneck)** 문제이고, 어텐션이 이를 완화합니다.

▶ 오른쪽 IDE의 `examples/01_rnn_forward_bptt.py` 를 실행해 보세요. RNN 순전파, BPTT, 수치 미분 검증, 긴 시퀀스에서 기울기 노름이 줄어드는 모습을 출력합니다.

## 핵심 개념 2: BPTT와 기울기 문제

### 시간축 역전파

손실이 각 시점의 손실 합이라면 L = Σ_t L_t입니다. h_t는 h_{t-1}에 의존하므로, 과거로 갈수록 연쇄 법칙이 반복됩니다.

$$
\frac{\partial L}{\partial h_t} = \frac{\partial L_t}{\partial h_t} + \frac{\partial L}{\partial h_{t+1}} \frac{\partial h_{t+1}}{\partial h_t}
$$

tanh의 미분은 1 − h_t²입니다. 따라서

$$
\frac{\partial h_{t+1}}{\partial h_t} = \text{diag}(1 - h_{t+1}^2)\, W_h
$$

역전파는 마지막 시점에서 시작해 다음을 반복합니다.

```python
dh_next = np.zeros(hidden)
for t in reversed(range(T)):
    dh = dY[t] @ Wy.T + dh_next
    dtanh = dh * (1 - H[t] ** 2)
    dWx += X[t][:, None] @ dtanh[None, :]
    dWh += H[t - 1][:, None] @ dtanh[None, :]
    dbh += dtanh
    dh_next = dtanh @ Wh.T
```

`dY[t]`는 시점 t의 로짓에 대한 손실 경사입니다. 언어 모델이면 소프트맥스 교차 엔트로피에서 (P_t − Y_t)/T가 됩니다.

### 기울기 소실과 폭발

위 식에서 과거로 한 시점 갈 때마다 **W_h와 tanh 미분이 곱해집니다.** W_h의 특이값이 1보다 작으면 기울기가 지수적으로 작아지고, 크면 지수적으로 커집니다.

```text
시퀀스 길이 60, 은닉 32, 무작위 W_h
  마지막 시점에서 1칸 전 기울기 노름: 0.72
  5칸 전: 0.048
  10칸 전: 0.0019
  20칸 전: 1.5e-06
  40칸 전: 6.5e-14
  59칸 전: 1.1e-20
```

기울기가 사라지면 앞쪽 단어의 정보가 학습되지 않습니다. "배송이 늦어서"의 "늦어서"가 50토큰 뒤의 예측에 영향을 주지 못합니다. 반대로 폭발하면 손실이 nan이 됩니다.

대응은 다음과 같습니다.

- **gradient clipping**: 기울기 노름이 임계값을 넘으면 비율을 맞춰 줄입니다. 폭발에는 효과적이고, 소실에는 근본 대책이 아닙니다.
- **게이트 구조**: LSTM·GRU가 셀 상태를 덧셈으로 갱신해 기울기가 덜 곱해지게 합니다.
- **잔차 연결·정규화**: 깊은 망에서 기울기 흐름을 돕습니다.
- **어텐션**: 먼 거리의 정보를 직접 참조합니다.

```python
norm = np.linalg.norm(grad)
if norm > clip:
    grad *= clip / norm
```

> [!WARNING]
> **truncated BPTT**를 쓸 때는 시퀀스를 자르는 지점에서 은닉 상태를 detach해야 합니다. 그렇지 않으면 잘린 구간을 넘어 그래프가 계속 이어져 메모리가 폭발합니다. PyTorch에서는 `h = h.detach()`로 명시합니다. 또한 배치마다 문장 길이가 다르면 패딩과 마스크가 필요하고, 패딩 위치의 손실은 0으로 만들어야 합니다.

## 핵심 개념 3: LSTM의 게이트

### 왜 게이트인가

RNN은 h_t = tanh(...)로 상태를 **덮어씁니다.** 새 정보가 들어올 때마다 과거가 비선형으로 압축됩니다. LSTM은 **셀 상태(cell state)** c_t를 별도로 두고, 덧셈으로 갱신합니다.

$$
c_t = f_t \odot c_{t-1} + i_t \odot g_t
$$

덧셈 경로는 기울기를 1에 가깝게 흘려보냅니다. f_t가 1에 가까우면 과거를 그대로 유지하고, 0에 가까우면 잊습니다. 이것이 장기 기억을 가능하게 합니다.

### 네 개의 게이트

$$
f_t = \sigma(x_t W_{xf} + h_{t-1} W_{hf} + b_f)
$$
$$
i_t = \sigma(x_t W_{xi} + h_{t-1} W_{hi} + b_i)
$$
$$
g_t = \tanh(x_t W_{xg} + h_{t-1} W_{hg} + b_g)
$$
$$
o_t = \sigma(x_t W_{xo} + h_{t-1} W_{ho} + b_o)
$$
$$
c_t = f_t \odot c_{t-1} + i_t \odot g_t, \qquad h_t = o_t \odot \tanh(c_t)
$$

- **망각 게이트(forget gate) f**: 셀 상태에서 무엇을 버릴지
- **입력 게이트(input gate) i**: 새 후보 g를 얼마나 받아들일지
- **셀 후보 g**: 새로 기억할 내용
- **출력 게이트(output gate) o**: 셀 상태 중 무엇을 은닉 상태로 내보낼지

```python
f = sigmoid(X[t] @ Wxf + h @ Whf + bf)
i = sigmoid(X[t] @ Wxi + h @ Whi + bi)
g = np.tanh(X[t] @ Wxg + h @ Whg + bg)
o = sigmoid(X[t] @ Wxo + h @ Who + bo)
c = f * c + i * g
h = o * np.tanh(c)
```

```mermaid
flowchart TB
    C["c_{t-1}"] --> MUL["× f_t"]
    MUL --> ADD["+ i_t ⊙ g_t"]
    ADD --> C2["c_t"]
    C2 --> TANH["tanh"]
    TANH --> MUL2["× o_t"]
    MUL2 --> H["h_t"]
    X["x_t, h_{t-1}"] --> F["f_t = σ(...)"]
    X --> I["i_t = σ(...)"]
    X --> G["g_t = tanh(...)"]
    X --> O["o_t = σ(...)"]
    F --> MUL
    I --> ADD
    G --> ADD
    O --> MUL2
```

### GRU

**GRU(Gated Recurrent Unit)** 는 LSTM을 단순화한 구조입니다. 셀 상태를 따로 두지 않고, **업데이트 게이트**와 **리셋 게이트**로 은닉 상태를 갱신합니다.

$$
z_t = \sigma(x_t W_{xz} + h_{t-1} W_{hz} + b_z), \qquad
r_t = \sigma(x_t W_{xr} + h_{t-1} W_{hr} + b_r)
$$
$$
\tilde{h}_t = \tanh\left(x_t W_{xh} + (r_t \odot h_{t-1}) W_{hh} + b_h\right), \qquad
h_t = (1 - z_t) \odot h_{t-1} + z_t \odot \tilde{h}_t
$$

파라미터가 LSTM보다 적고 학습이 빠른 편입니다. 성능은 과제에 따라 다르며, "GRU가 항상 낫다"고 말할 수 없습니다.

| | 단순 RNN | LSTM | GRU |
|---|---|---|---|
| 게이트 | 없음 | 망각·입력·출력 + 셀 상태 | 업데이트·리셋 |
| 파라미터(D=100,H=128) | 29,312 | 117,248 | 87,936 |
| 장기 기억 | 약함 | 강함 | 중간~강함 |
| 학습 속도 | 빠름 | 느림 | 중간 |

### 파라미터 수

은닉 H, 입력 D일 때 LSTM은 게이트 4개 각각 W_x(D,H), W_h(H,H), b(H)를 가집니다.

$$
4 \times (DH + H^2 + H)
$$

D=100, H=128이면 4 × (12,800 + 16,384 + 128) = 117,248개입니다. GRU는 게이트 3개분이라 약 3/4입니다.

▶ 오른쪽 IDE의 `examples/02_lstm_gates.py` 를 실행해 보세요. 망각 게이트를 1과 0으로 고정했을 때 셀 상태가 유지·소거되는 모습, LSTM과 GRU의 파라미터 수, RNN과 LSTM의 기울기 흐름을 비교합니다.

## 핵심 개념 4: 문자 단위 언어 모델

### 다음 글자 예측

언어 모델은 앞의 토큰들이 주어졌을 때 다음 토큰의 확률을 예측합니다.

$$
P(w_{1:T}) = \prod_{t=1}^{T} P(w_t \mid w_{<t})
$$

문자 단위 모델은 토큰이 글자입니다. 어휘가 작고 미등록어가 없어 작은 실험에 적합합니다. 문장 부호·띄어쓰기·오타까지 학습한다는 단점도 있습니다.

```python
for t in range(T - 1):
    logits = Y[t]
    loss_t = cross_entropy(logits, targets[t])
```

### 퍼플렉시티

**퍼플렉시티(perplexity)** 는 평균 교차 엔트로피에 지수를 취한 값입니다.

$$
\text{PPL} = \exp\left(-\frac{1}{T}\sum_{t=1}^{T}\log P(w_t \mid w_{<t})\right)
$$

"모델이 다음 글자를 고를 때 평균적으로 몇 개의 후보를 고민하는가"로 읽습니다. 어휘 30개짜리 균등 분포 모델의 PPL은 30입니다. 학습이 진행되면 5~10까지 내려갑니다. PPL은 같은 토큰화·어휘에서만 비교해야 합니다. 문자 단위와 서브워드 단위의 PPL은 직접 비교할 수 없습니다.

### 생성

학습된 모델로 글을 만들 때는 마지막 글자의 확률 분포에서 다음 글자를 뽑고, 그것을 다시 입력으로 넣습니다.

```python
for _ in range(40):
    logits = model(prev_char)
    p = softmax(logits / temperature)
    nxt = rng.choice(V, p=p)
    out.append(nxt)
    prev_char = nxt
```

temperature가 1이면 학습 분포 그대로, 1보다 작으면 보수적, 크면 다양하지만 엉뚱해집니다. greedy로 가장 높은 글자만 고르면 반복에 빠지기 쉽습니다.

▶ 오른쪽 IDE의 `examples/03_char_lm.py` 를 실행해 보세요. 짧은 한국어 말뭉치로 문자 RNN을 학습하고, 손실·퍼플렉시티·생성 문장을 출력합니다.

## 핵심 개념 5: RNN을 언제 쓰고 무엇을 조심하는가

### RNN vs 트랜스포머

트랜스포머는 시퀀스를 병렬로 처리하고 어텐션으로 먼 거리를 직접 연결합니다. 긴 문맥과 대규모 학습에서 RNN보다 유리합니다. 그래서 2017년 이후 대부분의 대형 모델은 트랜스포머를 씁니다.

그런데 RNN이 완전히 사라진 것은 아닙니다.

- **스트리밍·저지연**: 토큰이 들어올 때마다 상태를 갱신하는 구조는 스트리밍에 유리합니다.
- **작은 모델·엣지**: 파라미터와 메모리가 작은 환경에서 여전히 쓰입니다.
- **시계열·센서**: NLP 밖에서는 RNN·GRU가 여전히 강한 베이스라인입니다.
- **교육·연구**: 순차 계산의 원리를 이해하는 데 필요합니다.

### 실무 함정

- **패딩과 마스크**: 배치에서 짧은 문장을 0으로 채우고, 손실과 어텐션에서 마스크합니다. 패딩 위치를 학습하면 모델이 패딩을 단서로 씁니다.
- **정렬·패킹**: PyTorch의 `pack_padded_sequence`로 실제 길이만 계산합니다.
- **gradient clipping**: RNN 학습의 기본값입니다. 보통 노름 1~5로 자릅니다.
- **초기 상태**: h_0를 0으로 두는 것이 일반적입니다. 학습 가능한 h_0를 쓰는 구현도 있습니다.
- **양방향**: 분류·NER에서는 앞뒤를 모두 보는 양방향 RNN이 강합니다. 언어 모델처럼 다음 토큰을 예측하는 과제에서는 미래를 보면 안 되므로 단방향입니다.
- **층 쌓기**: 여러 층 RNN을 쌓으면 표현력이 늘지만 기울기 문제도 커집니다. 잔차 연결과 정규화를 함께 씁니다.

> [!TIP]
> RNN 코드를 디버깅할 때는 **한 시점만** 먼저 맞추세요. T=1로 두고 순전파·손실·역전파를 확인한 뒤 T를 늘립니다. 시점 루프의 인덱스(`H[t-1]` vs `H[t]`), 초기 상태, 마스크를 순서대로 확인하면 대부분의 버그를 찾을 수 있습니다.

## 실무에서는

**짧은 시퀀스부터 시작합니다.** T=5~20에서 모델이 학습되는지 확인하고 늘립니다. 긴 시퀀스에서 갑자기 성능이 떨어지면 기울기 소실, 패딩, 절단 위치를 의심합니다.

**기울기 노름을 기록합니다.** 학습 중 층별·시점별 기울기 노름을 로그로 남깁니다. clipping이 얼마나 자주 걸리는지, 기울기가 0에 가까운지 확인합니다. 이것만으로도 학습 불안정의 원인을 절반은 찾습니다.

**언어 모델 평가는 토큰화와 함께.** 퍼플렉시티는 어휘·토큰화·문맥 길이가 같을 때만 비교합니다. 한국어는 형태소·서브워드·문자 단위가 섞이므로, 숫자만 보고 모델을 고르지 않습니다.

**생성 품질은 지표와 사람이 함께.** PPL이 낮아도 반복·표류·사실 오류가 있을 수 있습니다. temperature·top-k·반복 페널티를 바꿔 가며 샘플을 직접 읽습니다.

**최신 모델과 비교합니다.** 작은 RNN이 베이스라인으로 유용하지만, 실제 서비스에서 긴 문맥이 필요하면 트랜스포머나 사전학습 모델을 검토합니다. RNN을 이해하는 것은 그 모델들의 순차적 직관과 어텐션의 필요를 이해하는 데 도움이 됩니다.

## 정리

- RNN은 은닉 상태를 시간축으로 갱신하며 같은 파라미터를 공유합니다. 가변 길이를 다루지만, 고정 크기 상태에 과거를 압축하는 병목이 있습니다.
- BPTT는 시간축으로 연쇄 법칙을 적용합니다. W_h와 tanh 미분의 반복 곱으로 기울기 소실·폭발이 생기고, clipping·게이트·어텐션이 대응책입니다.
- LSTM은 셀 상태를 덧셈으로 갱신하고 망각·입력·출력 게이트로 정보 흐름을 조절합니다. GRU는 이를 단순화한 구조입니다.
- 문자 단위 언어 모델은 다음 글자를 예측하고, 퍼플렉시티로 평가하며, 확률 분포에서 샘플링해 생성합니다.
- RNN은 스트리밍·소형 모델·시계열에서 여전히 쓰이고, 긴 문맥·대규모 학습에서는 트랜스포머가 우세합니다.

실습 과제에서는 `sigmoid`, `rnn_forward`, `sequence_loss`, `rnn_backward`, `train_rnn`, `lstm_forward`를 구현합니다. 채점은 수치 미분과의 상대 오차, 시퀀스 손실, 다음 토큰 예측 정확도, LSTM 게이트의 유지·소거 동작, 시드 재현성을 확인합니다.

## 다음 강의 예고

다음 강의 [seq2seq와 어텐션](/courses/nlp/04-neural-foundations/04-seq2seq-attention)에서는 인코더-디코더 구조로 입력 시퀀스를 다른 시퀀스로 변환합니다. 고정 크기 벡터의 병목을 어텐션이 어떻게 완화하는지, 정렬(alignment)이 어떻게 학습되는지 직접 확인합니다.

## 더 읽을거리

- Elman, "Finding Structure in Time", *Cognitive Science*, 1990. 단순 순환 신경망의 고전입니다.
- Hochreiter, Schmidhuber, "Long Short-Term Memory", *Neural Computation*, 1997. LSTM의 원 논문입니다.
- Cho 외, "Learning Phrase Representations using RNN Encoder–Decoder for Statistical Machine Translation", EMNLP 2014. GRU와 seq2seq를 다룹니다.
- Bengio, Simard, Frasconi, "Learning Long-Term Dependencies with Gradient Descent is Difficult", 1994. 기울기 소실의 고전적 분석입니다.
- Jurafsky, Martin, *Speech and Language Processing* 3판의 Recurrent Neural Networks 장.
