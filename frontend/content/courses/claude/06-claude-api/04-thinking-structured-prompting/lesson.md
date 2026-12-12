---
title: "사고·구조화 출력·프롬프트"
summary: "모델이 더 깊이 생각하게 하는 사고 설정과, 응답을 스키마에 맞춰 받는 구조화 출력, Claude에 맞는 프롬프트 작성법을 다룹니다. adaptive thinking과 effort, JSON Schema 강제, 긴 문서·도구·평가를 함께 설계하는 법을 익힙니다."
duration: 55
level: 고급
tags: [claude-api, thinking, structured-output, prompting, evals]
requiresKey: false
objectives:
  - adaptive thinking과 effort가 응답 품질·비용에 미치는 영향을 설명할 수 있다
  - 모델 세대별 사고 설정의 차이와 피해야 할 레거시 설정을 구분할 수 있다
  - 구조화 출력으로 스키마에 맞는 JSON을 받고 검증할 수 있다
  - Claude에 맞는 역할·예시·형식·긴 문맥 프롬프트를 작성할 수 있다
  - 사고·구조화·프롬프트 변경을 평가셋으로 비교할 수 있다
---

## 왜 필요한가요?

모델의 답이 "대체로 맞지만 가끔 틀리는" 단계에 들어서면 두 가지 요구가 생깁니다. 어려운 문제에서는 **더 깊이 생각하게** 하고, 제품에 넣을 때는 **형식이 정확한 출력**을 받아야 합니다. 그리고 둘 다 프롬프트에 따라 결과가 크게 달라집니다.

```mermaid
flowchart LR
    A[요청] --> B{복잡한 추론이<br/>필요한가?}
    B -->|예| C[adaptive thinking<br/>+ effort 상향]
    B -->|아니요| D[effort 하향<br/>비용·지연 절감]
    C --> E{기계가 읽을<br/>형식이 필요한가?}
    D --> E
    E -->|예| F[output_config.format<br/>JSON Schema]
    E -->|아니요| G[텍스트 + 명확한 형식 지시]
    F --> H[검증 · 저장]
    G --> H
```

이 강의는 세 가지를 연결합니다. 사고 설정은 **얼마나 일할지**, 구조화 출력은 **어떤 모양으로 받을지**, 프롬프트는 **무엇을 어떤 맥락에서 할지**를 정합니다. 하나만 바꾸면 다른 둘의 효과가 가려지므로, 함께 설계하고 함께 평가해야 합니다.

## 핵심 개념 1: adaptive thinking과 effort

현재 Claude 5 세대 모델은 **adaptive thinking**을 씁니다. 모델이 요청의 복잡도를 보고 스스로 사고 여부와 깊이를 정합니다. 별도로 켤 필요가 없고, 대부분 기본으로 켜져 있습니다.

```python
response = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=16_000,
    thinking={"type": "adaptive", "display": "summarized"},
    messages=[{"role": "user", "content": "1071과 462의 최대공약수를 구하고 풀이를 보여 줘"}],
)
```

`display`는 사고 내용을 얼마나 보여 줄지 정합니다.

| 값 | 응답 | 용도 |
|---|---|---|
| `"omitted"` (기본) | `thinking` 블록은 오지만 텍스트는 비어 있음 | 지연 최소화, 사용자에게 숨김 |
| `"summarized"` | 요약된 사고 텍스트 | 디버깅·설명·프롬프트 개선 |

`"omitted"`여도 과금은 전체 사고 토큰에 대해 이뤄집니다. 숨긴다고 싸지지 않습니다.

### effort

`output_config.effort`는 응답 전체에 얼마나 노력을 쏟을지 정합니다. adaptive 모드에서는 사고의 빈도와 깊이에도 영향을 줍니다.

| 수준 | 느낌 | 쓰임 |
|---|---|---|
| `low` | 빠르고 짧음 | 분류·추출·간단한 변환 |
| `medium` | 균형 | 일반 대화·요약 |
| `high` | 깊은 분석 | 코드 리뷰·계획 |
| `xhigh` | 더 깊음 | 어려운 디버깅·수학 |
| `max` | 최대 | 실패 비용이 큰 일회성 작업 |

모델별 기본 effort는 다릅니다. Fable 5.2와 Sonnet 5.5는 `high`, Opus 5.5와 Haiku 5.5는 `medium`이 기본입니다. 기본값을 명시하는 것은 생략과 같으므로 캐시를 깨지 않습니다.

비용을 줄이고 싶으면 **먼저 effort를 낮춥니다.** 사고를 끄는 것보다 전체 응답을 작게 만드는 편이 자연스럽고, 모델이 필요한 만큼만 일합니다.

> [!IMPORTANT]
> 사고 토큰은 출력 토큰으로 청구되고 `max_tokens`에 포함됩니다. `max_tokens`를 작게 잡으면 사고하다가 답을 쓰기 전에 잘릴 수 있습니다. 사고를 쓰는 요청은 출력 여유를 넉넉히 둡니다.

### 사고 블록을 보존한다

도구를 쓰는 대화에서 assistant 메시지의 `thinking` 블록을 다음 요청에 **그대로** 돌려보내야 합니다. `signature`가 붙어 있고, 수정하거나 일부만 빼면 400 오류가 납니다. SDK가 메시지를 누적해 준다면 자동으로 처리되지만, 직접 메시지를 조립한다면 주의합니다.

## 핵심 개념 2: 모델 세대별 차이와 레거시

사고 설정은 모델 세대에 따라 크게 다릅니다.

| 모델 세대 | 사고 | `budget_tokens` | `disabled` |
|---|---|---|---|
| Claude 5 세대 (Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5) | adaptive 기본 | 거부(400) | 모델별로 거부 또는 제한 |
| Opus 4.6, Sonnet 4.6 | 기본 꺼짐, adaptive 설정 가능 | 지원하지만 deprecated | 지원 |
| Opus 4.5, Sonnet 4.5, Haiku 4.5 | 기본 꺼짐 | 지원 | 지원 |

새 코드에서 `thinking: {"type": "enabled", "budget_tokens": 8000}`을 쓰면 최신 모델에서는 400이 납니다. 이 방식은 **수동 확장 사고**로, 4.6 세대에서 deprecated 되었고 그 이후 모델에서는 받지 않습니다. 기존 코드를 마이그레이션할 때 가장 먼저 걷어내야 할 설정입니다.

`disabled`도 모델마다 다릅니다. 예를 들어 Sonnet 5.5는 `disabled`를 거부하고, 업프론트 사고를 끄려면 `{"type": "between_tools"}`를 씁니다. Haiku 5.5는 effort가 `high` 이하일 때 `disabled`를 받습니다. 어떤 값이 가능한지는 Models API의 `capabilities.thinking.types`로 확인할 수 있습니다.

> [!WARNING]
> "생각을 끄면 싸진다"는 오해가 있습니다. 최신 모델에서는 사고가 기본이고 끌 수 없는 경우가 많습니다. 비용을 줄이려면 effort를 낮추고 `max_tokens`와 프롬프트를 조정합니다. 사고를 억지로 끄려다 400을 맞거나, 껐을 때 도구 호출을 텍스트로 흘리는 부작용을 겪습니다.

## 핵심 개념 3: 구조화 출력

"JSON으로 답해 줘"라고 프롬프트에 쓰면 대개 JSON이 오지만, 항상 파싱 가능한 것은 아닙니다. 코드 블록으로 감싸거나, 필드를 빼거나, 타입을 바꾸는 일이 생깁니다. **구조화 출력**은 스키마를 요청에 넣어 이를 강제합니다.

```python
response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    messages=[{"role": "user", "content": "이 이메일에서 이름·이메일·관심 플랜·데모 희망 여부를 추출해 줘: ..."}],
    output_config={
        "format": {
            "type": "json_schema",
            "schema": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "email": {"type": "string"},
                    "plan_interest": {"type": "string"},
                    "demo_requested": {"type": "boolean"},
                },
                "required": ["name", "email", "plan_interest", "demo_requested"],
                "additionalProperties": False,
            },
        }
    },
)
```

응답의 텍스트 블록에 스키마를 만족하는 JSON이 들어옵니다.

### SDK 도우미

파이썬 SDK는 Pydantic 모델을 넘기면 스키마 변환·검증·파싱을 해 줍니다.

```python
from pydantic import BaseModel

class ContactInfo(BaseModel):
    name: str
    email: str
    plan_interest: str
    demo_requested: bool

response = client.messages.parse(
    model="claude-opus-5-5",
    max_tokens=1024,
    messages=[{"role": "user", "content": "..."}],
    output_format=ContactInfo,
)
print(response.parsed_output)
```

타입스크립트는 Zod 스키마를 `zodOutputFormat()`으로 감싸 `messages.parse()`에 넘깁니다.

### 스키마 제한

구조화 출력은 JSON Schema의 부분집합을 씁니다.

- 객체는 `additionalProperties: false`를 둡니다.
- `required`를 명시합니다.
- 지원하지 않는 제약(`minimum`, `maxLength` 등)은 SDK가 설명으로 옮기거나 거부할 수 있습니다.
- 임의 키를 가진 객체가 필요하면 `dict`/`record` 대신 키를 아는 중첩 모델을 씁니다. 모르는 키는 빈 객체로만 채워질 수 있습니다.

### 결과를 검증한다

스키마를 통과해도 **의미**가 맞는지는 별개입니다. 이메일 형식, 날짜 범위, 허용된 enum 값은 애플리케이션에서 한 번 더 검증합니다. `parsed_output`이 `None`일 수 있으므로 존재를 확인하고, 없으면 실패로 처리합니다.

> [!TIP]
> 도구 입력에도 `strict: true`를 쓸 수 있습니다. 도구 스키마와 구조화 출력을 같은 JSON Schema 사고로 관리하면, 모델이 만드는 모든 구조를 일관되게 검증할 수 있습니다.

## 핵심 개념 4: Claude에 맞는 프롬프트

프롬프트 작성법은 모델 세대마다 조금씩 달라집니다. 현재 Claude에 잘 맞는 원칙을 정리합니다.

### 역할과 맥락을 먼저

```text
너는 B2B SaaS의 결제 지원 전문가다.
고객은 한국어로 문의하고, 답변은 존댓말로 쓴다.
환불은 14일 이내 전액, 이후에는 부분 환불 규정을 따른다.
```

역할은 "무엇을 하는 사람인지"를 정하고, 맥락은 판단 기준을 줍니다. 역할만 요란하게 쓰고 기준을 주지 않으면 일반적인 답이 나옵니다.

### XML 태그로 구역을 나눈다

긴 프롬프트에서 지시·자료·예시가 섞이면 모델이 어디를 따라야 할지 헷갈립니다.

```text
<instructions>아래 문서에서 환불 기간만 찾아 한 문장으로 답한다.</instructions>
<document>...</document>
<examples>
  <example><input>...</input><output>...</output></example>
</examples>
```

태그 이름은 자유롭지만, 일관되게 씁니다.

### 긴 문서는 앞에, 질문은 뒤에

긴 자료를 먼저 두고 질문을 뒤에 두는 구성이 일반적입니다. 모델이 자료를 읽은 뒤 질문을 만나게 됩니다. 자료가 여러 개면 각각을 태그로 구분하고, 어느 자료를 근거로 답해야 하는지 명시합니다.

### 하지 말 것보다 할 것을

"추측하지 마세요"보다 "문서에 없으면 '문서에서 찾을 수 없습니다'라고 답하세요"가 실행 가능합니다. 부정 지시는 모델이 무엇을 해야 하는지 비워 둡니다. 금지와 대안을 함께 씁니다.

### 형식을 구체적으로

"간결하게"는 사람마다 다릅니다. "세 문장", "표의 각 행은 파일:줄", "JSON 필드는 name과 reason 두 개"처럼 셉니다. 구조화 출력을 쓸 수 있으면 프롬프트 대신 스키마로 강제합니다.

### 예시를 쓴다

분류·추출·문체 작업은 좋은 예시 두세 개가 긴 설명보다 효과적입니다. 예시는 실제 입력 분포를 대표해야 하며, 경계 사례를 하나 포함합니다. 예시가 너무 많으면 토큰과 편향이 늘어납니다.

### 생각은 effort로 조절한다

"단계별로 생각해" 같은 문장은 최신 모델에서 특별한 스위치가 아닙니다. 깊이를 원하면 effort를 올리고, 한 턴만 깊게 하려면 그 요청에 집중할 맥락을 줍니다. 프롬프트에 "천천히"를 반복하는 것보다 효과적입니다.

### 프롬프트를 쪼갠다

한 요청에 추출·요약·번역·검증을 모두 넣으면 각 단계의 품질을 측정하기 어렵습니다. 단계를 나누고 중간 결과를 검증합니다. 비용은 늘 수 있지만 실패 원인을 찾을 수 있습니다.

### 고쳐 쓰기: 한 번 따라가기

나쁜 프롬프트 하나를 고쳐 봅시다.

```text
이 계약서에서 중요한 내용을 뽑아서 JSON으로 줘. 정확하게.
```

빠진 것이 많습니다. 어떤 필드가 필요한지, 값의 형식은 무엇인지, 문서에 없을 때 어떻게 할지, 어느 언어로 쓸지가 없습니다. 고친 프롬프트는 다음과 같습니다.

```text
<role>너는 B2B 계약 검토 보조다. 답은 한국어로 쓴다.</role>
<task>아래 계약서에서 계약 상대, 시작일, 종료일, 자동 갱신 여부, 해지 통보 기간을 추출한다.</task>
<rules>
- 문서에 없는 값은 null 로 둔다. 추측하지 않는다.
- 날짜는 YYYY-MM-DD 형식으로 쓴다.
- 해지 통보 기간은 일 단위 정수로 쓴다. 예: 30
</rules>
<document>...</document>
<output_format>output_config 의 JSON Schema 를 따른다.</output_format>
```

차이는 길이가 아니라 **결정해야 할 것들을 미리 결정했다**는 점입니다. 필드, null 처리, 날짜 형식, 단위가 정해져 있으므로 평가도 필드 단위로 할 수 있습니다.

## 핵심 개념 5: 평가로 바꾼다

프롬프트·사고·스키마 변경은 **느낌**이 아니라 **평가**로 판단합니다. 평가셋은 제품의 실제 입력 분포를 대표해야 하며, 변경할 때마다 같은 셋을 돌려 비교합니다.

1. **대표 입력 20~100개**를 고정합니다. 실제 고객 문의, 코드 diff, 문서 발췌에서 뽑습니다.
2. **정답 또는 채점 기준**을 만듭니다. 분류는 라벨, 추출은 필드 값, 요약은 체크리스트.
3. **자동 채점**을 붙입니다. 스키마 통과율, 필드 정확도, 금지 표현, 도구 호출 순서.
4. **비용·지연**을 함께 기록합니다. 품질이 1% 오르고 비용이 3배면 선택은 달라집니다.
5. **회귀를 막습니다.** 프롬프트 파일을 버전 관리하고, 변경 시 평가를 돌립니다.

| 지표 | 무엇을 보나 |
|---|---|
| 스키마 통과율 | 구조화 출력이 파싱되는 비율 |
| 필드 정확도 | 추출 값이 정답과 일치하는 비율 |
| 거절·회피율 | 답할 수 있는데 거절한 비율 |
| 도구 선택 정확도 | 기대한 도구를 부른 비율 |
| 비용·지연 | 요청당 비용, 첫 토큰·전체 시간 |

## 실무에서는

**사고는 어려운 작업에만.** 분류·추출에 높은 effort를 쓰면 비용만 늘고 정확도는 비슷합니다. 작업 난이도에 따라 effort를 라우팅합니다.

**구조화 출력을 계약으로.** 다운스트림 시스템이 소비하는 JSON은 스키마로 고정하고, 스키마 변경을 코드 리뷰 대상으로 둡니다. 프롬프트에 "JSON"이라고 쓰는 것과 스키마를 강제하는 것은 신뢰도가 다릅니다.

**캐시와 사고의 상호작용을 본다.** 사고 설정이나 effort를 바꾸면 메시지 캐시가 무효화될 수 있습니다. 캐시를 쓰는 요청은 설정을 고정합니다.

**사고 내용을 사용자에게 그대로 보여 주지 않는다.** `summarized`는 디버깅용입니다. 제품에는 결론과 근거를 별도 형식으로 보여 주고, 내부 추론을 그대로 노출하지 않습니다.

**프롬프트를 코드처럼 다룬다.** 파일로 두고, 버전을 붙이고, 평가셋과 함께 커밋합니다. 콘솔에서 만지고 끝내면 재현할 수 없습니다.

## 정리

- 현재 모델은 adaptive thinking이 기본이고, `effort`로 사고 깊이와 응답 규모를 조절합니다.
- 사고 토큰은 출력으로 과금되고 `max_tokens`에 포함됩니다. 사고 블록은 도구 대화에서 그대로 보존합니다.
- 수동 `budget_tokens`는 4.6 세대에서 deprecated, 최신 모델에서는 거부됩니다. 모델별 `disabled`·`between_tools` 지원을 확인합니다.
- 구조화 출력은 `output_config.format`의 JSON Schema로 강제하고, SDK의 parse 도우미와 애플리케이션 검증을 함께 씁니다.
- 좋은 프롬프트는 역할·맥락, 구역 태그, 긴 문서 우선, 긍정 지시, 구체적 형식, 대표 예시를 갖춥니다.
- 프롬프트·사고·스키마 변경은 고정 평가셋의 품질·비용·지연으로 비교합니다.

## 다음 강의 예고

다음 모듈 [보안](/courses/claude/07-team-security-trends/01-security)에서는 지금까지 만든 자동화와 API를 안전하게 운영하는 법을 다룹니다. 권한 모델, 샌드박스, 프롬프트 인젝션, 비밀 보호, 감사를 한자리에서 정리합니다.

## 더 읽을거리

- [Thinking](https://platform.claude.com/docs/en/build-with-claude/thinking)
- [Effort](https://platform.claude.com/docs/en/build-with-claude/effort)
- [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
- [Strict tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use)
- [Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)
