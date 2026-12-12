---
title: "디코딩 전략"
summary: "같은 언어 모델에서도 토큰을 고르는 방법에 따라 결과가 달라집니다. greedy와 빔 서치, temperature·top-k·top-p 샘플링, 반복 페널티, 문법 제약 디코딩을 작은 확률 분포로 직접 비교합니다."
duration: 55
level: 중급
tags: [nlp, decoding, beam-search, temperature, top-p, constrained-decoding]
requiresKey: false
objectives:
  - greedy와 빔 서치의 탐색 방식과 각각의 실패 양상을 설명할 수 있다
  - temperature·top-k·top-p가 다음 토큰 분포를 어떻게 바꾸는지 구현하고 비교할 수 있다
  - 반복 페널티와 n-gram 금지가 생성 품질에 미치는 영향을 설명할 수 있다
  - 문법·스키마 제약 디코딩의 원리와 구현상 한계를 설명할 수 있다
  - 과제에 맞는 디코딩 전략과 평가 지표를 선택할 수 있다
---

## 왜 필요한가요?

언어 모델은 다음 토큰의 확률 분포를 출력합니다. 그 분포에서 **어떤 토큰을 고르는가**는 모델 밖의 결정입니다. 같은 모델, 같은 프롬프트라도 greedy로 고르면 안전하고 반복적인 문장이, 샘플링으로 고르면 다양하지만 들쭉날쭉한 문장이 나옵니다. 검색 서비스의 요약과 창작 도구의 스토리 생성은 같은 전략을 쓸 수 없습니다.

디코딩은 제품 요구사항과 직결됩니다. JSON 응답이 반드시 스키마를 지켜야 하는 API, 같은 입력에 같은 답을 줘야 하는 고객 지원, 다양한 아이디어를 원하는 브레인스토밍은 서로 다른 목표를 갖습니다. 또한 빔 서치가 항상 greedy보다 좋다는 통념은 번역·요약에서는 대체로 맞지만, 개방형 생성에서는 오히려 지루하고 반복적인 결과를 만들기 쉽습니다.

이 강의에서는 작은 확률 분포를 손으로 조작하며 각 전략의 동작을 확인합니다. 마지막으로 JSON·날짜 같은 구조를 **문법 수준에서 강제**하는 제약 디코딩을 구현합니다. 모델의 지식을 바꾸지 않고도 출력 형식을 보장하는 방법과, 그 대가로 잃는 것도 함께 봅니다.

## 핵심 개념 1: Greedy와 빔 서치

### Greedy

가장 단순한 방법은 매 스텝 확률이 가장 높은 토큰을 고르는 것입니다.

```python
def greedy(logits):
    return int(logits.argmax())
```

빠르고 결정적입니다. 같은 입력이면 같은 출력이 나오므로 재현성과 캐싱에 유리합니다. 하지만 **근시안적**입니다. 지금 가장 좋아 보이는 토큰이 전체 문장에서 최선이 아닐 수 있습니다. 한 번 잘못 고른 토큰은 되돌릴 수 없고, "The" 다음에 항상 같은 "weather"를 고르는 식으로 반복에 빠지기 쉽습니다.

### 빔 서치

**빔 서치(beam search)** 는 상위 k개의 부분 시퀀스(빔)를 유지하며 탐색합니다. 각 스텝에서 모든 빔의 다음 토큰 후보를 펼치고, 누적 로그 확률이 높은 k개만 남깁니다.

$$
\text{score}(y_{1:t}) = \sum_{i=1}^{t}\log P(y_i \mid y_{<i})
$$

```text
스텝 1: 후보 A(0.5), B(0.3), C(0.2)  → 빔 2개: A, B
스텝 2: A→A1(0.4), A→A2(0.3), B→B1(0.6)
        누적: A1(-0.69), B1(-0.51), A2(-1.20)
        → 빔 2개: B1, A1
```

빔이 종료 토큰을 만나면 완료된 후보로 옮기고, 남은 빔으로 탐색을 계속합니다. 최종적으로 완료 후보 중 점수가 가장 높은 것을 고릅니다.

### 길이 정규화

로그 확률은 음수이고 토큰이 늘수록 작아집니다. 그대로 비교하면 **짧은 문장이 유리**합니다. 그래서 길이로 나누는 **길이 정규화(length normalization)** 를 적용합니다.

$$
\text{score}_{\text{norm}} = \frac{\sum \log P}{t^\alpha}
$$

α는 보통 0.6~1.0 사이입니다. α=0이면 정규화 없음, α=1이면 평균 로그 확률입니다. 번역처럼 정답 길이가 어느 정도 정해진 과제에서는 길이 페널티를 함께 쓰기도 합니다.

### 언제 쓰는가

- **빔 서치가 유리**: 번역, 음성 인식, 요약처럼 정답과 가까운 출력을 원하고 다양성이 덜 중요한 과제. BLEU·ROUGE 같은 지표와 상관이 높은 편입니다.
- **빔 서치가 불리**: 이야기·광고 문구·대화처럼 다양한 출력이 필요한 과제. 빔 서치는 확률이 높은 안전한 문장으로 수렴해 지루해집니다.

> [!NOTE]
> 빔 서치는 계산량이 빔 크기에 비례합니다. 빔 5면 매 스텝 5배의 후보를 평가합니다. 배치 서빙에서는 메모리와 지연이 함께 늘어나므로, 빔 크기와 최대 길이를 예산 안에서 정해야 합니다.

## 핵심 개념 2: Temperature 샘플링

### 로짓 나누기

**temperature** T는 로짓을 나누는 값입니다.

$$
P(x_i) = \frac{\exp(z_i / T)}{\sum_j \exp(z_j / T)}
$$

- T < 1: 분포가 뾰족해져 확률 높은 토큰이 더 자주 선택됩니다. T→0이면 greedy에 가까워집니다.
- T = 1: 모델이 학습한 분포 그대로입니다.
- T > 1: 분포가 평평해져 다양해지지만, 문법이 깨지거나 엉뚱한 토큰이 나옵니다.

```python
def apply_temperature(logits, temperature):
    if temperature <= 0:
        return (logits == logits.max()).float()   # argmax 원-핫
    return logits / temperature
```

### 샘플링

소프트맥스로 확률을 만들고 `multinomial`로 하나를 뽑습니다.

```python
probs = torch.softmax(logits, dim=-1)
next_id = torch.multinomial(probs, 1)
```

greedy와 달리 매번 결과가 달라질 수 있습니다. 재현성이 필요하면 시드를 고정하고, 같은 시드·같은 배치 구성에서만 재현된다는 점을 기억해야 합니다. 배치 크기나 다른 요청의 길이가 바뀌면 난수 소비 순서가 달라질 수 있습니다.

| temperature | 분포 | 결과 |
|---|---|---|
| 0.2 | 매우 뾰족 | 거의 greedy, 반복적 |
| 0.7 | 약간 뾰족 | 안정적이면서 약간의 다양성 |
| 1.0 | 원래 분포 | 모델이 학습한 다양성 |
| 1.5 | 평평 | 창의적이지만 일관성 저하 |

## 핵심 개념 3: Top-k와 Top-p

### Top-k

상위 k개 토큰만 남기고 나머지를 -∞로 만듭니다.

```python
def top_k_filter(logits, k):
    values, indices = torch.topk(logits, k)
    out = torch.full_like(logits, float("-inf"))
    out[indices] = values
    return out
```

k가 작으면 안전하고, 크면 다양합니다. 문제는 분포의 모양을 무시한다는 것입니다. 어떤 문맥에서는 상위 3개가 거의 전부이고, 어떤 문맥에서는 상위 50개가 비슷한 확률을 가질 수 있습니다. 고정 k는 이 차이를 반영하지 못합니다.

### Top-p (nucleus sampling)

**top-p** 또는 **nucleus sampling** 은 누적 확률이 p를 넘는 최소 집합만 남깁니다.

```python
def top_p_filter(logits, p):
    sorted_logits, sorted_idx = torch.sort(logits, descending=True)
    probs = torch.softmax(sorted_logits, dim=-1)
    cumulative = torch.cumsum(probs, dim=-1)
    keep = cumulative - probs < p          # p를 넘기기 전까지
    keep[0] = True                         # 최소 1개
    filtered = torch.full_like(logits, float("-inf"))
    filtered[sorted_idx[keep]] = logits[sorted_idx[keep]]
    return filtered
```

p=0.9면 "가능성이 높은 토큰들을 합쳐 90%가 될 때까지" 남깁니다. 분포가 뾰족하면 후보가 몇 개, 평평하면 수십 개가 됩니다. 그래서 top-k보다 문맥에 유연하게 대응합니다. 일반적으로 top-k와 top-p를 함께 쓰고, temperature로 전체적인 다양성을 조절합니다.

> [!WARNING]
> top-p 필터를 적용한 뒤 **다시 소프트맥스**를 해야 합니다. 필터링 전 확률을 그대로 쓰면 남은 후보의 합이 1이 아니게 되어 샘플링이 왜곡됩니다. 구현 순서는 temperature → top-k → top-p → softmax → multinomial입니다.

▶ 오른쪽 IDE의 `examples/02_sampling.py` 를 실행해 보세요. 하나의 로짓 벡터에 temperature·top-k·top-p를 적용해 후보 수, 엔트로피, 샘플 분포가 어떻게 바뀌는지 출력합니다.

```mermaid
flowchart LR
    L["로짓 (V)"] --> T["temperature"]
    T --> K["top-k"]
    K --> P["top-p"]
    P --> S["softmax"]
    S --> M["multinomial"]
    M --> N["다음 토큰"]
```

### 변형: min-p와 typical sampling

top-p는 누적 확률로 후보를 자르지만, 분포가 매우 뾰족할 때도 후보를 너무 많이 남길 수 있습니다. **min-p** 는 최대 확률에 비례하는 문턱을 두어, 최대 확률의 일정 비율보다 낮은 토큰을 제거합니다. 분포가 뾰족하면 후보가 적고, 평평하면 많아집니다. **typical sampling** 은 정보량이 평균에 가까운 토큰을 선호해, 지나치게 뻔한 토큰과 지나치게 희귀한 토큰을 함께 줄입니다. 이런 변형은 라이브러리마다 이름과 기본값이 다르므로, 파라미터를 바꿀 때는 구현 정의를 확인해야 합니다. 또한 top-p와 min-p를 동시에 적용하면 필터가 중첩되어 후보가 예상보다 빠르게 줄 수 있습니다.

### 평가에서의 함정

샘플링 기반 생성은 한 번의 결과로 품질을 판단하기 어렵습니다. 같은 프롬프트로 여러 번 생성해 평균과 분산을 보고, 반복률·고유 n-gram 비율·길이 분포를 함께 측정합니다. 지표가 좋아져도 특정 프롬프트에서 형식이 깨지면 서비스에서는 실패입니다. 자동 지표와 함께 표본을 사람이 읽는 검수가 필요합니다.

## 핵심 개념 4: 반복과 길이 제어

### 반복 페널티

같은 토큰이 반복되는 것을 줄이려면 이전에 나온 토큰의 로짓을 낮춥니다.

$$
z_i \leftarrow \begin{cases} z_i / \rho & z_i > 0 \\ z_i \cdot \rho & z_i \le 0 \end{cases}
$$

ρ > 1이면 양의 로짓은 줄고 음의 로짓은 더 커져 해당 토큰의 확률이 낮아집니다. **presence penalty** 는 한 번이라도 나온 토큰에 고정 페널티를 주고, **frequency penalty** 는 등장 횟수에 비례해 페널티를 줍니다.

```python
def repetition_penalty(logits, recent_ids, rho=1.2):
    for i in set(recent_ids):
        logits[i] = logits[i] / rho if logits[i] > 0 else logits[i] * rho
    return logits
```

페널티가 너무 세면 필요한 반복(예: "the", 조사, 구분자)까지 억제해 문장이 어색해집니다. 창문 크기(최근 몇 개만 볼지)를 정하는 것도 중요합니다.

### n-gram 금지

같은 n-gram이 다시 나오지 않게 하는 방법도 있습니다. `no_repeat_ngram_size=3`이면 이전에 나온 3-gram의 마지막 토큰을 후보에서 제외합니다. 반복은 강하게 줄지만, 긴 문서에서 불가피한 반복까지 막아 문장이 끊길 수 있습니다.

### 종료 조건

생성은 다음 중 하나로 멈춥니다.

- 종료 토큰(`<eos>`)이 나옴
- 최대 토큰 수에 도달
- 특정 문자열(예: 닫는 중괄호)이 완성됨
- 사용자 중단

종료 토큰을 학습 데이터에서 충분히 보지 못한 모델은 멈추지 않고 계속 생성할 수 있습니다. 최대 길이를 반드시 두고, 잘린 출력도 처리하는 로직이 필요합니다.

## 핵심 개념 5: 제약 디코딩

### 왜 필요한가

LLM에게 "JSON으로 답해"라고 프롬프트해도 따옴표를 빠뜨리거나 설명을 덧붙이는 경우가 있습니다. 파싱 실패는 서비스 장애로 이어집니다. **제약 디코딩(constrained decoding)** 은 매 스텝 허용되는 토큰 집합을 계산해, 문법에 맞는 토큰만 선택하게 합니다.

```text
스키마: {"status": "ok" | "error", "count": 정수}
현재 상태: {"status": "
허용 토큰: "ok" 또는 "error"를 시작할 수 있는 토큰만
```

### 문법을 상태 기계로

정규식이나 JSON 스키마를 **유한 상태 기계(finite state machine)** 로 바꿉니다. 각 상태에서 가능한 다음 문자·토큰 집합을 계산하고, 그 집합에 없는 토큰의 로짓을 -∞로 만듭니다. 모델은 허용된 후보 안에서 확률적으로 선택합니다.

```python
def constrained_pick(logits, allowed_ids):
    mask = torch.full_like(logits, float("-inf"))
    mask[allowed_ids] = logits[allowed_ids]
    return int(mask.argmax())
```

토큰 경계와 문법 문자 경계가 어긋날 수 있으므로, 토크나이저의 토큰 사전을 스캔해 "이 상태에서 이 토큰을 붙이면 문법을 계속 만족하는가"를 미리 계산하는 방식이 일반적입니다. 라이브러리는 이 계산을 자동화합니다.

### 대가

- **품질 저하 가능**: 모델이 원래 선호하던 표현을 막으면 문장이 부자연스러워집니다. 제약이 강할수록 자유도가 줄어듭니다.
- **계산 비용**: 상태와 토큰 조합을 미리 계산하고, 매 스텝 마스크를 적용해야 합니다.
- **복잡한 문법**: 재귀 구조나 긴 문맥에서는 상태가 커집니다.
- **의미 보장은 아님**: 형식이 맞아도 내용이 틀릴 수 있습니다. 스키마 검증과 값 검증을 별도로 해야 합니다.

> [!TIP]
> 구조화 출력이 필요하면 세 층을 함께 쓰세요. (1) 프롬프트와 예시로 형식을 알려 주고, (2) 제약 디코딩이나 함수 호출로 형식을 강제하고, (3) 파싱 후 스키마·값 검증을 합니다. 하나만 믿으면 조용히 깨지는 경우가 생깁니다.

▶ 오른쪽 IDE의 `examples/03_constrained.py` 를 실행해 보세요. 날짜 형식 `YYYY-MM-DD`를 상태 기계로 강제해, 제약 없는 greedy가 만든 잘못된 문자열과 비교합니다.

## 실무에서는

**과제별로 전략을 고릅니다.** 분류·추출처럼 정답이 하나에 가까우면 greedy나 낮은 temperature가 낫습니다. 번역·요약은 빔 서치와 길이 정규화를 검토합니다. 대화·창작은 top-p 0.9 전후와 temperature 0.7~1.0에서 시작해 사용자 평가로 조정합니다.

**지표를 먼저 정합니다.** 정답이 있는 과제는 exact match·F1·BLEU·ROUGE, 개방형은 다양성(diversity)·반복률·사람 선호를 봅니다. greedy와 샘플링을 같은 지표로 비교하면 공정하지 않습니다. 샘플링은 여러 번 생성해 평균과 분산을 봅니다.

**재현성과 캐싱.** greedy는 결정적이므로 응답 캐싱이 쉽습니다. 샘플링은 시드를 고정해도 서버 배치·하드웨어·라이브러리 버전에 따라 달라질 수 있습니다. 같은 입력에 같은 답이 필요한 서비스라면 temperature를 0으로 두거나, 샘플링 결과를 캐시합니다.

**지연과 비용.** 빔 서치와 큰 top-k는 후보 평가를 늘립니다. 자기회귀 생성은 토큰 수에 비례해 시간이 늘어나므로, 최대 길이와 조기 종료를 명확히 합니다. KV 캐시를 쓰면 같은 문맥의 재계산을 줄일 수 있습니다.

**평가 세트를 고정합니다.** 디코딩 파라미터를 바꿀 때마다 평가 세트와 프롬프트를 고정하고, 변경 전후를 같은 조건에서 비교합니다. 프롬프트와 디코딩을 동시에 바꾸면 무엇이 효과를 냈는지 알 수 없습니다.

**안전 필터와 함께.** 유해한 출력을 막는 필터는 디코딩 후에 적용하는 경우가 많습니다. 제약 디코딩으로 특정 토큰을 막을 수도 있지만, 우회 표현까지 막지는 못합니다. 필터와 사후 검증을 함께 설계합니다.

## 정리

- greedy는 빠르고 결정적이지만 근시안적이며 반복에 약합니다. 빔 서치는 상위 k개를 유지해 더 높은 확률의 시퀀스를 찾습니다.
- 빔 서치는 번역·요약처럼 정답에 가까운 출력에 유리하고, 개방형 생성에서는 지루해질 수 있습니다. 길이 정규화가 필요합니다.
- temperature는 분포의 뾰족함을, top-k는 후보 수를, top-p는 누적 확률로 후보 집합을 조절합니다. 순서는 temperature → top-k → top-p → softmax입니다.
- 반복 페널티와 n-gram 금지는 반복을 줄이지만, 필요한 반복까지 막을 수 있습니다.
- 제약 디코딩은 문법 상태에서 허용 토큰만 남겨 형식을 보장합니다. 형식이 맞아도 내용 검증은 별도로 해야 합니다.

실습 과제에서는 `greedy`, `beam_search`, `apply_temperature`, `top_k_filter`, `top_p_filter`, `repetition_penalty`를 구현합니다. 채점은 선택 순서, 빔의 누적 점수, 필터 후 후보 집합, 확률 합, 반복 토큰의 로짓 변화를 확인합니다.

## 다음 강의 예고

다음 강의 [BERT와 T5 계열](/courses/nlp/05-transformers/05-bert-t5-families)에서는 디코더 전용 GPT와 다른 구조를 봅니다. 양방향 인코더 BERT의 마스크 언어 모델, 인코더-디코더 T5의 스팬 손상 복원, ELECTRA와 ModernBERT 같은 변형을 비교하고, 어떤 과제에 어떤 구조를 골라야 하는지 정리합니다.

## 더 읽을거리

- Holtzman 외, "The Curious Case of Neural Text Degeneration", ICLR 2020. nucleus sampling(top-p)의 동기와 실험을 설명합니다.
- Fan, Lewis, Dauphin, "Hierarchical Neural Story Generation", ACL 2018. top-k 샘플링을 사용한 초기 사례입니다.
- Freitag, Al-Onaizan, "Beam Search Strategies for Neural Machine Translation", 2017. 빔 서치와 길이 정규화를 체계적으로 비교합니다.
- Willard, Louf, "Efficient Guided Generation for Large Language Models", 2023. 정규식 기반 제약 디코딩을 설명합니다.
- OpenAI 문서의 temperature·top_p 권장 사용법. 두 값을 동시에 크게 바꾸지 말라는 실무 지침을 확인할 수 있습니다.
