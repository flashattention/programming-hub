---
title: "전이 학습과 Hugging Face 생태계"
summary: "처음부터 학습하는 대신 사전학습된 표현을 과제에 재사용하는 전이 학습의 절차를 익힙니다. 헤드 교체, 동결과 미세 조정, 토크나이저 정렬, 모델 카드 읽기, Hugging Face 라이브러리의 역할을 정리합니다."
duration: 55
level: 중급
tags: [nlp, transfer-learning, huggingface, transformers, finetuning, model-card]
requiresKey: false
objectives:
  - 사전학습과 파인튜닝의 역할 차이를 설명하고 과제에 맞는 절차를 설계할 수 있다
  - 특징 추출·전체 파인튜닝·부분 파인튜닝의 비용과 성능 차이를 비교할 수 있다
  - 토크나이저와 체크포인트를 일치시키고 특수 토큰·최대 길이를 설정할 수 있다
  - 모델 카드에서 라이선스·학습 데이터·한계·권장 사용법을 읽어낼 수 있다
  - 작은 모델로 사전학습→헤드 교체→파인튜닝 흐름을 직접 실행할 수 있다
---

## 왜 필요한가요?

고객 문의 분류기를 만든다고 합시다. 라벨이 붙은 데이터는 500건, 어휘는 2만 개입니다. 처음부터 트랜스포머를 학습시키면 수십억 토큰의 텍스트가 필요합니다. 500건으로는 문법과 상식은커녕 단어의 의미도 제대로 배우지 못합니다.

**전이 학습(transfer learning)** 은 이 문제를 뒤집습니다. 대규모 텍스트로 이미 언어를 배운 모델을 가져와, 우리 과제에 맞게 조금만 조정합니다. 사전학습은 "언어의 일반 능력"을, 파인튜닝은 "우리 업무의 결정 경계"를 담당합니다. 데이터가 적을수록 이 방식의 가치가 큽니다.

Hugging Face는 이 흐름을 표준화한 생태계입니다. `transformers`로 모델과 토크나이저를 불러오고, `datasets`로 데이터를 처리하고, `Trainer`로 학습 루프를 돌립니다. 모델 허브에는 수십만 개의 체크포인트와 모델 카드가 있습니다. 하지만 **아무 모델이나 골라 쓰면 되는 것은 아닙니다.** 토크나이저가 다르면 토큰 ID가 어긋나고, 라이선스가 상업적 사용을 막을 수 있고, 학습 데이터의 편향이 그대로 전이됩니다.

이 강의는 절차와 판단 기준을 다룹니다. 샌드박스에는 `transformers`·`datasets`가 설치되어 있지 않으므로, 라이브러리 사용법은 코드 읽기로 보여 주고 실행 예제는 PyTorch로 같은 흐름을 축소해 구현합니다. 실제 프로젝트에서는 이 흐름을 Hugging Face API로 옮기면 됩니다.

## 핵심 개념 1: 사전학습과 파인튜닝

### 두 단계

- **사전학습(pre-training)**: 대규모 말뭉치에서 언어 모델 목표(MLM, 인과 LM 등)로 학습합니다. 목적은 특정 과제가 아니라 일반적인 표현 학습입니다.
- **파인튜닝(fine-tuning)**: 사전학습된 가중치에서 시작해, 과제 데이터와 손실로 추가 학습합니다.

```text
대규모 텍스트 → [사전학습] → 일반 표현 → [파인튜닝] → 우리 과제 모델
```

파인튜닝은 크게 세 방식으로 나뉩니다.

| 방식 | 학습 대상 | 장점 | 단점 |
|---|---|---|---|
| 특징 추출 | 헤드만 | 빠름, 데이터 적어도 안정 | 성능 상한 낮음 |
| 전체 파인튜닝 | 모든 파라미터 | 성능 좋음 | 메모리·시간 큼, 과적합 위험 |
| 부분 파인튜닝 | 상위 층·어댑터 | 비용과 성능 절충 | 설계에 따라 편차 |

### 헤드 교체

사전학습 모델의 출력은 과제와 맞지 않습니다. BERT의 `[CLS]` 위에 분류용 선형 층을 새로 붙입니다.

```python
from transformers import AutoModelForSequenceClassification

model = AutoModelForSequenceClassification.from_pretrained(
    "bert-base-multilingual-cased",
    num_labels=3,
)
```

`num_labels`를 지정하면 기존 헤드를 버리고 새 헤드를 초기화합니다. 이때 경고가 나오는 것이 정상입니다. 헤드는 무작위로 시작하므로, 학습 초반에는 손실이 크게 나옵니다.

토큰 분류(NER)는 토큰마다 라벨을 예측하는 헤드를 붙입니다.

```python
from transformers import AutoModelForTokenClassification
model = AutoModelForTokenClassification.from_pretrained(name, num_labels=9)
```

### 무엇을 얼릴까

- 데이터가 매우 적고 과제가 단순하면 **인코더를 얼리고 헤드만** 학습합니다. 빠르고 과적합이 적습니다.
- 데이터가 수천 건 이상이면 **전체 파인튜닝**이 보통 더 좋습니다.
- 계산이 제한되면 **상위 몇 층만** 학습하거나 LoRA 같은 어댑터를 씁니다.

동결은 `requires_grad=False`로 합니다.

```python
for p in model.base_model.parameters():
    p.requires_grad = False
```

동결하면 옵티마이저가 그 파라미터를 갱신하지 않습니다. 다만 드롭아웃과 배치 정규화의 동작은 그대로이므로, 평가 모드 전환은 별도로 해야 합니다.

## 핵심 개념 2: Hugging Face 생태계

### 라이브러리의 역할

| 라이브러리 | 역할 |
|---|---|
| `transformers` | 모델·토크나이저·학습 설정·Trainer |
| `datasets` | 데이터 로드·매핑·캐싱·스트리밍 |
| `tokenizers` | 빠른 서브워드 토크나이저 구현 |
| `accelerate` | 장치·분산 학습·혼합 정밀도 추상화 |
| `evaluate` | 지표 계산 |
| `peft` | LoRA·어댑터 같은 파라미터 효율적 학습 |
| `safetensors` | 안전하고 빠른 가중치 형식 |

### 모델 불러오기

```python
from transformers import AutoTokenizer, AutoModelForSequenceClassification

name = "bert-base-multilingual-cased"
tok = AutoTokenizer.from_pretrained(name)
model = AutoModelForSequenceClassification.from_pretrained(name, num_labels=3)

batch = tok(["배송이 늦어요", "환불하고 싶어요"],
            padding=True, truncation=True, max_length=128,
            return_tensors="pt")
logits = model(**batch).logits
```

`Auto*` 클래스는 체크포인트의 설정을 읽어 알맞은 클래스를 고릅니다. 같은 이름의 토크나이저와 모델을 함께 불러와야 합니다. 토크나이저만 다른 모델 것으로 바꾸면 토큰 ID가 어긋나 성능이 무너집니다.

### 모델 카드 읽기

모델 카드에서 확인할 항목은 다음과 같습니다.

- **학습 데이터**: 언어, 도메인, 시점, 크기. 우리 도메인과 얼마나 다른가.
- **목표**: MLM, 인과 LM, 대조 학습 등. 과제와 맞는가.
- **최대 길이**: 512인지 8,192인지. 긴 문서를 어떻게 자를 것인가.
- **토크나이저**: 어휘 크기, 언어 지원, 특수 토큰.
- **라이선스**: 상업적 사용, 재배포, 파생 모델 조건.
- **알려진 한계**: 편향, 환각, 특정 언어 성능.
- **권장 사용법**: 접두사, 정규화, 프롬프트 형식.

> [!WARNING]
> 모델 허브의 체크포인트는 언제든 갱신될 수 있습니다. `from_pretrained("org/model")`만 쓰면 어느 리비전을 받았는지 재현하기 어렵습니다. `revision="<commit>"`으로 고정하고, 토크나이저·설정·가중치를 함께 보관하세요.

### 체크포인트 선택

같은 모델 이름에도 여러 리비전과 크기가 있습니다. `base`, `large`, `multilingual`, `domain-specific` 같은 변형은 토크나이저와 학습 데이터가 다릅니다. 작은 모델부터 시작해 성능이 부족할 때 키우는 것이 비용 효율적입니다. 또한 파인튜닝된 체크포인트를 그대로 쓰면 우리 과제와 라벨 체계가 맞지 않을 수 있습니다. `from_pretrained`로 불러온 모델이 어떤 데이터로 학습되었는지 모델 카드에서 확인하고, 필요하면 헤드를 새로 초기화합니다.

## 핵심 개념 3: 데이터와 토크나이저

### 토큰화와 정렬

```python
enc = tok(texts, truncation=True, max_length=256)
```

- `truncation=True`는 최대 길이를 넘는 토큰을 자릅니다. 뒤쪽 정보를 잃을 수 있으므로, 긴 문서는 청크로 나누는 편이 낫습니다.
- `padding=True`는 배치에서 가장 긴 시퀀스에 맞춰 패딩합니다. 동적 패딩은 배치마다 길이를 맞춰 계산을 줄입니다.
- `return_tensors="pt"`는 PyTorch 텐서로 반환합니다.

토큰 분류에서는 서브워드가 단어보다 많아 정렬이 필요합니다. `word_ids()`로 각 서브워드가 원래 단어의 몇 번째인지 알 수 있습니다. 첫 서브워드에만 라벨을 주고 나머지는 `-100`으로 두는 방식이 일반적입니다.

```python
word_ids = enc.word_ids(batch_index=0)
prev = None
for i, wid in enumerate(word_ids):
    if wid is None:
        labels[i] = -100          # 특수 토큰
    elif wid != prev:
        labels[i] = word_labels[wid]
    else:
        labels[i] = -100          # 같은 단어의 연속 서브워드
    prev = wid
```

### 데이터 분할과 누수

학습·검증·테스트를 나눌 때 같은 문서에서 나온 청크가 양쪽에 들어가지 않게 해야 합니다. 고객 문의를 무작위로 나누면 거의 같은 문장이 학습과 평가에 동시에 들어가 성능이 과대평가됩니다. **그룹 분할**이나 시간 기준 분할을 검토합니다.

### 클래스 불균형

분류 데이터에서 특정 라벨이 90%를 차지하면 정확도는 높아 보이지만 소수 클래스를 못 잡습니다. 클래스 가중치, 오버샘플링, 임계값 조정을 검토하고, 정밀도·재현율·F1을 함께 봅니다.

▶ 오른쪽 IDE의 `examples/01_pretrain_then_finetune.py` 를 실행해 보세요. 작은 인코더를 자가 지도 목표로 사전학습한 뒤, 헤드를 붙여 적은 라벨로 파인튜닝하는 흐름을 출력합니다.

## 핵심 개념 4: 학습 설정

### 주요 하이퍼파라미터

| 항목 | 일반적인 시작값 | 비고 |
|---|---|---|
| 학습률 | 2e-5 ~ 5e-5 | 전체 파인튜닝 기준 |
| 배치 | 16 ~ 32 | 메모리에 맞게 |
| 에포크 | 2 ~ 4 | 작은 데이터는 더 적게 |
| 워머프 | 전체의 6~10% | 초기 불안정 완화 |
| weight decay | 0.01 | AdamW |
| 최대 길이 | 128 ~ 512 | 과제에 따라 |

헤드만 학습할 때는 학습률을 더 크게(예: 1e-3) 잡을 수 있습니다. 인코더는 고정되어 있으므로 헤드가 빠르게 수렴해야 합니다.

### Trainer

```python
from transformers import Trainer, TrainingArguments

args = TrainingArguments(
    output_dir="out",
    learning_rate=3e-5,
    per_device_train_batch_size=16,
    num_train_epochs=3,
    evaluation_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="f1",
    warmup_ratio=0.06,
    weight_decay=0.01,
    seed=42,
)
trainer = Trainer(model=model, args=args,
                  train_dataset=train_ds, eval_dataset=val_ds,
                  tokenizer=tok, compute_metrics=compute_metrics)
trainer.train()
```

`load_best_model_at_end=True`는 검증 지표가 가장 좋은 체크포인트를 복원합니다. `metric_for_best_model`을 정확도로 둘지 F1로 둘지는 과제에 따라 다릅니다.

### 조기 종료와 과적합

검증 손실이 오르는데 학습 손실이 내려가면 과적합입니다. 에포크를 줄이고, 드롭아웃을 높이고, weight decay를 조정하고, 데이터를 늘립니다. 작은 데이터에서 검증 지표가 진동하면 여러 시드로 반복해 평균을 봅니다.

```mermaid
flowchart LR
    A["원본 데이터"] --> B["토큰화"]
    B --> C["학습·검증 분할"]
    C --> D["사전학습 모델"]
    D --> E["헤드 교체"]
    E --> F["파인튜닝"]
    F --> G["검증 지표"]
    G --> H{"최고 체크포인트?"}
    H -->|예| I["저장"]
    H -->|아니오| F
```

▶ 오른쪽 IDE의 `examples/02_freeze_and_head.py` 를 실행해 보세요. 동결·해제에 따른 학습 가능 파라미터 수, 헤드 교체, 경사 흐름을 확인합니다.

## 핵심 개념 5: 모델 선택과 평가

### 후보를 좁히는 순서

1. **과제 유형**에 맞는 아키텍처를 고릅니다. 분류·NER는 인코더, 번역·요약은 인코더-디코더, 생성은 디코더.
2. **언어**가 지원되는지 확인합니다. 한국어라면 한국어 말뭉치로 학습된 모델을 우선합니다.
3. **길이**가 과제에 충분한지 봅니다. 긴 문서라면 긴 문맥 모델이나 청크 전략이 필요합니다.
4. **라이선스**와 배포 조건을 확인합니다.
5. **크기와 지연**이 예산에 맞는지 측정합니다.
6. 우리 데이터로 **소규모 파일럿**을 돌려 봅니다. 벤치마크 점수보다 우리 평가 세트의 성능이 중요합니다.

### 평가

- **분류**: 정확도, 정밀도, 재현율, F1, 혼동 행렬. 라벨별 성능을 봅니다.
- **NER**: 개체 단위 F1. 토큰 단위 F1은 경계 오류를 과소평가할 수 있습니다.
- **검색·임베딩**: Recall@k, MRR, nDCG.
- **생성**: BLEU·ROUGE는 참고용, 사람 평가와 오류 분석을 함께.

평가 세트는 학습에 쓰지 않은 데이터여야 하고, 실제 배포 분포를 반영해야 합니다. 시간이 지나면 분포가 바뀌므로 주기적으로 재평가합니다.

### 작은 모델과 큰 모델 사이

모든 과제에 LLM이 필요한 것은 아닙니다. 라벨이 충분한 분류·NER에서는 BERT-base급 모델이 훨씬 적은 비용으로 충분한 성능을 내는 경우가 많습니다. 반면 라벨이 거의 없고 과제가 다양하면 LLM의 제로샷·퓨샷 능력이 유리합니다. 절충안은 작은 모델을 파인튜닝하고, 어려운 사례만 LLM으로 보내는 **라우팅**입니다. 비용은 평균 지연과 토큰 사용량으로 측정하고, 품질은 어려운 사례에서 비교합니다. 모델 크기 자체보다 **우리 데이터에서의 오류 비용**이 선택 기준입니다.

> [!TIP]
> 파인튜닝 전에 **제로샷 베이스라인**을 만드세요. 사전학습 모델의 임베딩으로 kNN 분류를 하거나, LLM 프롬프트로 예측한 결과가 좋은 기준이 됩니다. 파인튜닝이 이 기준을 크게 못 넘으면 복잡도를 늘릴 이유가 없습니다.

## 실무에서는

**작은 데이터로 과적합 테스트를 합니다.** 학습 데이터 20건만으로 손실이 0에 가까워지는지 확인합니다. 안 되면 토크나이저·라벨·헤드·학습률 중 하나가 틀렸습니다.

**토크나이저를 먼저 고정합니다.** 모델을 바꿀 때 토크나이저도 함께 바꾸고, 전처리·특수 토큰·최대 길이를 다시 확인합니다. 토크나이저 변경은 입력 분포를 바꾸므로 조용한 성능 저하를 일으킵니다.

**체크포인트를 고정합니다.** 리비전 해시, 라이브러리 버전, CUDA·PyTorch 버전을 기록합니다. 같은 코드로 같은 결과가 나오지 않으면 디버깅이 불가능합니다.

**비용을 측정합니다.** 파인튜닝 비용과 추론 비용은 다릅니다. 추론이 대부분인 서비스라면 작은 모델과 양자화가 유리할 수 있습니다. 학습 비용만 보고 모델을 고르지 않습니다.

**라이선스를 확인합니다.** 연구용 모델, 비상업 라이선스, 데이터 사용 제한이 있습니다. 파생 모델의 라이선스 조건도 함께 확인합니다.

**배포 후 모니터링.** 입력 길이, 라벨 분포, 신뢰도, 오류율을 추적합니다. 분포가 바뀌면 재학습이나 임계값 조정이 필요합니다.

## 정리

- 전이 학습은 사전학습된 일반 표현을 과제 데이터로 조정합니다. 데이터가 적을수록 효과가 큽니다.
- 특징 추출은 헤드만, 전체 파인튜닝은 모든 파라미터, 부분 파인튜닝은 일부만 학습합니다. 비용과 성능의 절충입니다.
- Hugging Face는 모델·토크나이저·데이터·학습 루프를 표준화합니다. 토크나이저와 체크포인트를 반드시 일치시키고 리비전을 고정합니다.
- 모델 카드에서 데이터·목표·길이·라이선스·한계를 확인합니다. 벤치마크보다 우리 평가 세트가 중요합니다.
- 학습률·배치·에포크·워머프를 과제에 맞추고, 조기 종료와 여러 시드로 과적합을 관리합니다.

실습 과제에서는 `freeze_encoder`, `unfreeze_encoder`, `trainable_parameter_count`, `finetune`을 구현합니다. 채점은 동결된 파라미터의 경사 부재, 학습 가능 파라미터 수, 헤드 학습 후 손실 감소와 정확도를 확인합니다.

## 다음 강의 예고

다음 강의 [분류·NER 파인튜닝](/courses/nlp/06-pretraining-finetuning/02-finetuning-classification-ner)에서는 헤드를 붙이는 구체적인 방법을 다룹니다. 분류의 `[CLS]` 풀링, 토큰 분류의 BIO 태깅과 서브워드 정렬, 클래스 불균형과 지표 선택, 과적합 대응을 실제 코드로 확인합니다.

## 더 읽을거리

- Devlin 외, "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding", NAACL 2019. 사전학습→파인튜닝 패러다임을 정리합니다.
- Hugging Face 문서의 "Fine-tune a pretrained model"과 `Trainer` 가이드.
- Howard, Ruder, "Universal Language Model Fine-tuning for Text Classification", ACL 2018. ULMFiT의 차등 학습률과 점진적 해동을 설명합니다.
- Bommasani 외, "On the Opportunities and Risks of Foundation Models", 2021. 전이 학습의 사회적·기술적 쟁점을 다룹니다.
