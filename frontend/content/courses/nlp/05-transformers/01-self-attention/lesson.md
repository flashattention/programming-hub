---
title: "셀프 어텐션 직접 구현"
summary: "Query·Key·Value의 직관에서 출발해 스케일드 닷 프로덕트 어텐션을 numpy로 구현합니다. 스케일이 필요한 이유, 인과 마스크와 패딩 마스크, 멀티 헤드 분할·결합을 확인하고 PyTorch 모듈로 옮깁니다."
duration: 60
level: 고급
tags: [nlp, transformer, self-attention, multi-head, masking, pytorch]
requiresKey: false
objectives:
  - Query·Key·Value와 닷 프로덕트 유사도로 어텐션 가중치가 만들어지는 과정을 설명할 수 있다
  - 스케일드 닷 프로덕트 어텐션을 numpy로 구현하고 마스크를 올바른 위치에 적용할 수 있다
  - 인과 마스크와 패딩 마스크의 목적 차이를 구분하고 한 텐서에 함께 적용할 수 있다
  - 멀티 헤드 어텐션의 분할·결합과 헤드별 표현 subspace의 의미를 설명할 수 있다
  - 어텐션의 계산 복잡도와 실무에서 자주 발생하는 모양·마스크 오류를 진단할 수 있다
---

## 왜 필요한가요?

앞 강의의 seq2seq 어텐션은 디코더가 인코더의 은닉 상태를 참조하는 구조였습니다. 트랜스포머는 이 아이디어를 **같은 시퀀스 안**으로 가져옵니다. 문장의 각 토큰이 문장의 다른 모든 토큰을 직접 보고 자기 표현을 갱신합니다. 이것이 **셀프 어텐션(self-attention)** 입니다.

RNN과 비교하면 차이가 분명합니다. RNN은 토큰을 순서대로 읽으므로 100번째 토큰이 1번째 토큰의 정보를 얻으려면 99번의 순환을 거쳐야 합니다. 셀프 어텐션은 한 층에서 곧바로 1번째 토큰을 참조합니다. 경로 길이가 1로 줄어 장거리 의존성을 학습하기 쉽고, 시퀀스의 모든 위치를 행렬 연산으로 한 번에 처리하므로 GPU에서 병렬화가 잘 됩니다. 오늘날 LLM의 거의 모든 구조가 이 연산을 중심으로 만들어져 있습니다.

하지만 셀프 어텐션은 **모양과 마스크**에서 실수가 잦은 연산이기도 합니다. 배치 축과 헤드 축을 바꾸다 차원이 뒤섞이고, 마스크를 softmax 뒤에 적용해 확률 합이 1이 아니게 만들고, 미래 토큰을 가려야 하는 언어 모델에서 마스크를 빼먹어 정답을 미리 보게 됩니다. 이런 버그는 손실이 비정상적으로 낮아지는 형태로 나타나기 때문에 발견이 늦습니다.

이 강의에서는 어텐션을 작은 숫자로 손으로 계산한 뒤 numpy로 구현하고, 마지막에 PyTorch 모듈로 옮깁니다. 샌드박스는 CPU만 쓰므로 모든 예제는 작은 텐서로 즉시 끝납니다.

## 핵심 개념 1: Query·Key·Value

### 도서관 비유

어텐션은 도서관 검색과 비슷합니다. 내가 찾는 주제가 **질의(Query)** 입니다. 각 책에는 주제를 요약한 **색인(Key)** 이 붙어 있습니다. 질의와 색인이 비슷할수록 그 책의 **내용(Value)** 을 많이 읽습니다. 최종 결과는 읽은 내용을 비중대로 섞은 요약입니다.

- **Query(Q)**: 지금 이 토큰이 무엇을 찾는가.
- **Key(K)**: 각 토큰이 자신을 어떻게 소개하는가.
- **Value(V)**: 실제로 전달할 정보.

셀프 어텐션에서는 Q, K, V가 모두 같은 입력 X에서 서로 다른 선형 변환으로 만들어집니다.

$$
Q = XW_Q,\qquad K = XW_K,\qquad V = XW_V
$$

X의 모양은 (배치, 시퀀스 길이, 차원)입니다. W_Q, W_K, W_V는 학습되는 행렬이고, Q·K·V는 같은 모양 (배치, 길이, d_k)를 갖습니다. 세 변환을 따로 두는 이유는 "무엇을 찾는지", "무엇으로 소개할지", "무엇을 전달할지"를 독립적으로 학습하기 위해서입니다.

### 닷 프로덕트 유사도

질의 q와 키 k의 유사도는 내적 q·k로 잽니다. 두 벡터가 같은 방향이면 큰 양수, 직교하면 0, 반대면 음수입니다. 모든 키에 대한 점수를 한 번에 계산하면 행렬 곱 QKᵀ가 됩니다. 결과 모양은 (배치, 길이, 길이)이고, i행 j열은 "i번째 토큰의 질의가 j번째 토큰의 키를 얼마나 좋아하는가"입니다.

```python
import numpy as np

X = np.array([[[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]])   # (1, 3, 2)
Wq = np.array([[1.0, 0.0], [0.0, 1.0]])
Q, K, V = X @ Wq, X @ Wq, X @ Wq
scores = Q @ K.transpose(0, 2, 1)                       # (1, 3, 3)
print(scores[0].round(2))
```

이 예에서는 Q와 K가 같으므로 각 토큰은 자기 자신과 가장 높은 점수를 갖습니다. 학습이 진행되면 W_Q와 W_K가 달라지면서 "주어는 동사를 찾는다", "대명사는 선행사를 찾는다" 같은 관계를 표현하게 됩니다.

## 핵심 개념 2: 스케일드 닷 프로덕트 어텐션

### 소프트맥스로 가중치 만들기

점수를 확률로 바꾸려면 각 행에 소프트맥스를 적용합니다.

$$
\text{Attention}(Q,K,V) = \text{softmax}\left(\frac{QK^\top}{\sqrt{d_k}}\right)V
$$

- QKᵀ: (배치, 길이, 길이) 점수 행렬
- √d_k로 나누기: 스케일 조정
- softmax: 각 행의 합을 1로 만드는 가중치
- 가중치 × V: (배치, 길이, d_v) 문맥 반영 출력

```python
def softmax(x, axis=-1):
    x = x - x.max(axis=axis, keepdims=True)
    e = np.exp(x)
    return e / e.sum(axis=axis, keepdims=True)

def scaled_dot_product_attention(Q, K, V, mask=None):
    d_k = Q.shape[-1]
    scores = Q @ K.transpose(0, 2, 1) / np.sqrt(d_k)
    if mask is not None:
        scores = np.where(mask, scores, -1e9)
    weights = softmax(scores, axis=-1)
    return weights @ V, weights
```

### 왜 √d_k로 나누는가

내적은 d_k개의 곱을 더한 값입니다. 각 성분이 평균 0, 분산 1인 독립 변수라면 내적의 분산은 d_k가 됩니다. d_k가 64면 점수의 표준편차가 약 8이 되어, 소프트맥스가 가장 큰 값 하나에 거의 모든 확률을 몰아줍니다. 그러면 경사가 거의 0이 되어 학습이 느려집니다. √d_k로 나누면 분산이 1로 돌아와 소프트맥스가 부드러워집니다.

```text
d_k = 4   점수 표준편차 ≈ 2   가중치가 비교적 고름
d_k = 256 점수 표준편차 ≈ 16  한 토큰에 확률이 집중
```

> [!NOTE]
> 스케일은 학습 안정성을 위한 것입니다. 추론 결과만 보면 스케일을 빼도 그럴듯한 어텐션이 나오지만, 학습 초기에 경사가 죽어 모델이 제대로 수렴하지 않을 수 있습니다. 직접 구현할 때 √d_k를 빠뜨리지 마세요.

### 마스크는 softmax 전에

마스크는 "보면 안 되는 위치"를 가리는 장치입니다. 두 종류가 있습니다.

- **패딩 마스크(padding mask)**: 배치 안에서 길이가 다른 문장을 맞추기 위해 넣은 패딩 토큰을 무시합니다.
- **인과 마스크(causal mask)**: 언어 모델에서 i번째 토큰이 i보다 뒤의 토큰을 보지 못하게 합니다. 미래 정답을 미리 보면 학습이 무의미해집니다.

마스크는 **softmax 직전**에 적용합니다. 가릴 위치의 점수를 아주 작은 값(예: -1e9)으로 바꾸면 소프트맥스 후 확률이 0에 가까워집니다. softmax 뒤에 0을 곱하면 행의 합이 1이 아니게 되어 출력 스케일이 달라집니다.

```python
def causal_mask(n):
    # True = 볼 수 있음. 아래삼각행렬
    return np.tril(np.ones((n, n), dtype=bool))
```

```mermaid
flowchart LR
    X["입력 X<br/>(B, T, D)"] --> Q["Q = XW_Q"]
    X --> K["K = XW_K"]
    X --> V["V = XW_V"]
    Q --> S["QKᵀ / √d_k<br/>(B, T, T)"]
    K --> S
    S --> M["마스크 적용<br/>미래·패딩 -∞"]
    M --> SM["행별 softmax"]
    SM --> O["가중 합 × V<br/>(B, T, d_v)"]
    V --> O
```

▶ 오른쪽 IDE의 `examples/01_scaled_dot_product.py` 를 실행해 보세요. 작은 행렬의 어텐션 가중치, 스케일 유무에 따른 분포 변화, 인과 마스크의 효과를 출력합니다.

## 핵심 개념 3: 멀티 헤드 어텐션

### 헤드 하나로는 부족하다

한 번의 어텐션은 하나의 유사도 패턴만 만듭니다. 실제 언어에서는 "주어-동사", "형용사-명사", "대명사-선행사" 같은 여러 관계를 동시에 봐야 합니다. **멀티 헤드 어텐션(multi-head attention)** 은 차원을 여러 조각으로 나눠 각 헤드가 독립적으로 어텐션을 수행하게 합니다.

$$
\text{head}_i = \text{Attention}(XW_Q^i, XW_K^i, XW_V^i)
$$

$$
\text{MultiHead}(X) = \text{Concat}(\text{head}_1,\dots,\text{head}_h)W_O
$$

각 헤드의 차원은 보통 d_model / h입니다. 예를 들어 d_model=512, h=8이면 헤드당 64차원입니다. 전체 계산량은 헤드 하나를 쓸 때와 비슷하게 유지하면서 표현 공간만 나눕니다. 마지막 W_O가 헤드들의 정보를 섞어 출력 차원을 d_model로 되돌립니다.

```python
def split_heads(X, n_heads):
    B, T, D = X.shape
    d = D // n_heads
    return X.reshape(B, T, n_heads, d).transpose(0, 2, 1, 3)  # (B, h, T, d)

def merge_heads(X):
    B, h, T, d = X.shape
    return X.transpose(0, 2, 1, 3).reshape(B, T, h * d)
```

### 헤드는 무엇을 배우는가

학습된 헤드를 조사하면 서로 다른 패턴이 나타납니다. 어떤 헤드는 바로 앞 토큰에 집중하고, 어떤 헤드는 문장의 첫 토큰이나 구분 토큰에 집중하며, 어떤 헤드는 특정 품사나 개체를 따라갑니다. 모든 헤드가 유용한 것은 아니고, 가지치기해도 성능이 크게 떨어지지 않는 헤드도 많습니다. "헤드 하나가 하나의 문법 규칙을 담당한다"는 식의 단정은 피해야 하지만, **여러 관점을 병렬로 학습한다**는 직관은 유효합니다.

> [!WARNING]
> 멀티 헤드에서 자주 하는 실수는 `transpose` 뒤에 `reshape`을 쓰는 것입니다. transpose는 메모리를 재배열하지 않으므로 reshape가 엉뚱한 순서로 데이터를 섞을 수 있습니다. numpy에서는 `transpose(...).reshape(...)`가 복사본을 만들지만, 프레임워크에 따라 `contiguous()`가 필요합니다. 헤드 축을 만들 때는 `(B, T, h, d) → (B, h, T, d)` 순서를 명시적으로 확인하세요.

▶ 오른쪽 IDE의 `examples/02_multihead.py` 를 실행해 보세요. 헤드 분할·결합의 모양 변화와, 헤드마다 다른 어텐션 패턴이 만들어지는 것을 출력합니다.

## 핵심 개념 4: PyTorch로 옮기기

### 모듈 구현

```python
import math
import torch
import torch.nn as nn

class MultiHeadAttention(nn.Module):
    def __init__(self, d_model, n_heads, dropout=0.0):
        super().__init__()
        assert d_model % n_heads == 0
        self.h = n_heads
        self.d = d_model // n_heads
        self.qkv = nn.Linear(d_model, 3 * d_model)
        self.out = nn.Linear(d_model, d_model)
        self.drop = nn.Dropout(dropout)

    def forward(self, x, mask=None):
        B, T, D = x.shape
        q, k, v = self.qkv(x).chunk(3, dim=-1)
        q = q.view(B, T, self.h, self.d).transpose(1, 2)
        k = k.view(B, T, self.h, self.d).transpose(1, 2)
        v = v.view(B, T, self.h, self.d).transpose(1, 2)
        scores = q @ k.transpose(-2, -1) / math.sqrt(self.d)
        if mask is not None:
            scores = scores.masked_fill(~mask, float("-inf"))
        w = self.drop(torch.softmax(scores, dim=-1))
        y = (w @ v).transpose(1, 2).contiguous().view(B, T, D)
        return self.out(y), w
```

`qkv` 하나의 Linear로 세 행렬을 한 번에 계산하면 행렬 곱을 세 번 하던 것을 한 번으로 줄일 수 있습니다. `chunk(3, dim=-1)`은 마지막 축을 셋으로 나눕니다. `masked_fill`은 마스크가 False인 위치를 -∞로 채웁니다. -∞에 softmax를 적용하면 정확히 0이 됩니다.

### 마스크 모양

마스크는 브로드캐스팅을 고려해 (T, T) 또는 (B, 1, T, T)로 만듭니다. 헤드 축은 1로 두면 모든 헤드에 같은 마스크가 적용됩니다. 패딩 마스크는 키 축(마지막 축)에 적용해야 합니다. 질의 축에 적용하면 "이 토큰의 출력을 버린다"는 뜻이 되어 패딩 토큰의 표현만 바뀌고, 다른 토큰이 패딩을 참조하는 것은 막지 못합니다.

```text
인과 마스크 (T=4)
[[1 0 0 0]
 [1 1 0 0]
 [1 1 1 0]
 [1 1 1 1]]
```

> [!CAUTION]
> `masked_fill(~mask, -inf)`에서 mask의 dtype이 bool이 아니면 반전이 의도대로 동작하지 않습니다. 또 모든 키가 가려진 행이 생기면 softmax가 NaN이 됩니다. 패딩만 있는 행이 없도록 하고, 필요하면 `-1e9`처럼 유한한 작은 값을 씁니다.

## 핵심 개념 5: 셀프 어텐션과 크로스 어텐션

지금까지는 Q, K, V가 모두 같은 X에서 나오는 **셀프 어텐션**을 다뤘습니다. 인코더-디코더 구조에서는 디코더가 인코더의 출력을 참조하는 **크로스 어텐션(cross-attention)** 을 씁니다.

- 셀프 어텐션: Q, K, V 모두 디코더(또는 인코더)의 현재 표현.
- 크로스 어텐션: Q는 디코더, K와 V는 인코더 출력.

```python
# 크로스 어텐션: 질의는 디코더, 키·값은 인코더
q = dec_out @ Wq          # (B, T_dec, d)
k = enc_out @ Wk          # (B, T_enc, d)
v = enc_out @ Wv
scores = q @ k.transpose(0, 2, 1)   # (B, T_dec, T_enc)
```

모양이 (T_dec, T_enc)가 되므로 디코더의 각 위치가 인코더의 어느 위치를 볼지 결정합니다. 번역에서 정렬(alignment)과 비슷한 역할을 합니다. 마스크는 인코더 쪽 패딩만 적용하고, 인과 마스크는 디코더의 셀프 어텐션에만 적용합니다.

## 핵심 개념 6: 복잡도와 실무적 한계

어텐션의 점수 행렬은 (T, T)입니다. 시퀀스 길이가 두 배가 되면 계산량과 메모리가 네 배가 됩니다. T=4,096이면 헤드 하나당 1,600만 개의 점수가 생깁니다. 긴 문맥을 다루는 연구가 **효율적 어텐션**, **희소 어텐션**, **FlashAttention** 같은 방향으로 진행된 이유입니다.

FlashAttention은 근사가 아니라 메모리 계층을 고려해 같은 어텐션을 더 빠르고 적은 메모리로 계산하는 기법입니다. 수학적 결과는 표준 어텐션과 같습니다. 반면 선형 어텐션이나 희소 어텐션은 계산을 근사하거나 제한하므로, 품질과 속도의 교환을 평가해야 합니다.

| 방식 | 복잡도 | 특징 |
|---|---|---|
| 표준 어텐션 | O(T²·d) | 정확, 구현 단순, 긴 문맥에 비쌈 |
| FlashAttention | O(T²·d) 계산, 메모리 절감 | 수치적으로 동일, 커널 최적화 |
| 희소·블록 어텐션 | O(T·√T·d) 수준 | 일부 위치만 참조, 근사 |
| 선형 어텐션 | O(T·d²) | 커널 근사, 품질 손실 가능 |

## 실무에서는

**모양을 먼저 고정합니다.** 어텐션 디버깅의 대부분은 (B, T, D)와 (B, h, T, d)를 혼동하는 데서 옵니다. 각 단계마다 `shape`을 찍고, 헤드 결합 후 차원이 입력과 같은지 확인합니다. `assert y.shape == x.shape`는 값싼 안전장치입니다.

**마스크를 단위 테스트합니다.** 인과 마스크가 있으면 i번째 출력은 i+1번째 입력을 바꿔도 변하지 않아야 합니다. 이 테스트 하나로 미래 정보 누출을 잡을 수 있습니다. 패딩 마스크는 패딩 토큰의 값을 바꿔도 실제 토큰의 출력이 변하지 않는지 확인합니다.

**어텐션 가중치를 곧 설명으로 믿지 않습니다.** 가중치가 높다고 그 토큰이 답에 인과적으로 중요했다는 뜻은 아닙니다. 어텐션은 여러 층과 헤드가 얽힌 계산의 일부이고, 잔차 연결과 FFN을 거치며 정보가 섞입니다. 해석에는 개입 실험이나 다른 기법이 필요합니다.

**드롭아웃 위치를 지킵니다.** 일반적으로 어텐션 가중치에 드롭아웃을 적용하고, 잔차와 FFN에도 적용합니다. 평가 시에는 `model.eval()`로 모두 끕니다. 어텐션 드롭아웃은 과적합을 줄이지만, 작은 데이터에서는 너무 세게 걸면 학습이 느려집니다.

**수치 안정성을 확인합니다.** softmax 전에 최댓값을 빼는 구현은 필수입니다. float16으로 학습할 때는 `-inf` 대신 유한한 큰 음수를 쓰거나, 마스크된 행이 생기지 않게 해야 NaN을 피할 수 있습니다. `torch.nn.functional.scaled_dot_product_attention`은 이런 처리를 내부에서 합니다.

**학습된 가중치의 재현성.** 어텐션은 초기화와 데이터 순서에 민감합니다. 시드를 고정하고, 같은 설정을 두 번 돌려 손실 곡선이 비슷한지 확인합니다. 특히 작은 모델에서 한 번의 실행 결과만 보고 구조를 비교하면 우연에 속기 쉽습니다.

## 정리

- 셀프 어텐션은 Q·K·V를 같은 입력에서 만들고, QKᵀ 유사도를 softmax로 정규화해 V를 가중 합합니다.
- √d_k 스케일은 점수 분산을 안정화해 소프트맥스가 한 위치에 몰리는 것을 막습니다.
- 마스크는 softmax 전에 적용합니다. 인과 마스크는 미래 정보를, 패딩 마스크는 빈 토큰을 가립니다.
- 멀티 헤드는 차원을 나눠 여러 관계를 병렬로 학습하고, W_O로 결합합니다. 헤드 축 변환에서 모양을 꼭 확인합니다.
- 크로스 어텐션은 질의를 디코더에서, 키·값을 인코더에서 가져옵니다. 표준 어텐션은 길이의 제곱에 비례합니다.

실습 과제에서는 `scaled_dot_product_attention`, `causal_mask`, `multi_head_attention`을 구현합니다. 채점은 출력 모양, 가중치 행의 합, 미래 토큰 누출 여부, 헤드 분할·결합의 일관성을 확인합니다.

## 다음 강의 예고

다음 강의 [트랜스포머 블록](/courses/nlp/05-transformers/02-transformer-block)에서는 어텐션 하나를 층으로 감쌉니다. 어텐션은 토큰의 순서를 모르기 때문에 위치 정보를 더해야 하고, 깊은 층을 안정적으로 학습시키기 위한 잔차 연결과 정규화, 그리고 비선형성을 담당하는 FFN을 결합해 하나의 블록을 완성합니다.

## 더 읽을거리

- Vaswani 외, "Attention Is All You Need", NeurIPS 2017. 트랜스포머와 스케일드 닷 프로덕트 어텐션의 원 논문입니다.
- Bahdanau, Cho, Bengio, "Neural Machine Translation by Jointly Learning to Align and Translate", ICLR 2015. 어텐션의 출발점입니다.
- Dao 외, "FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness", NeurIPS 2022. 어텐션 커널 최적화를 설명합니다.
- PyTorch 문서의 `torch.nn.functional.scaled_dot_product_attention` 항목. 마스크와 수치 안정성 처리를 확인할 수 있습니다.
