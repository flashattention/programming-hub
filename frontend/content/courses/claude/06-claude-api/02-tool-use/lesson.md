---
title: "도구 사용"
summary: "모델이 내 함수를 부르게 만드는 방법을 배웁니다. 도구 스키마와 설명 설계, tool_use와 tool_result의 왕복, 병렬 호출과 오류 처리, 서버 도구와 MCP 커넥터를 익힌 뒤 가짜 모델로 도구 루프를 직접 구현합니다."
duration: 60
level: 고급
tags: [claude-api, tool-use, function-calling, mcp, agent-loop]
requiresKey: false
objectives:
  - 도구 정의의 필수 요소와 좋은 설명·스키마를 작성할 수 있다
  - tool_use와 tool_result의 왕복 순서를 지키는 루프를 구현할 수 있다
  - 병렬 도구 호출과 도구 오류를 올바르게 처리할 수 있다
  - 클라이언트 도구와 서버 도구·MCP 커넥터의 차이를 설명할 수 있다
  - 도구 실행을 정책과 관측 가능성으로 감싼 루프를 작성할 수 있다
---

## 왜 필요한가요?

모델은 글을 잘 쓰지만, 여러분의 데이터베이스를 조회하거나 주문을 환불하거나 파일을 읽을 수는 없습니다. 그런 일을 하려면 모델이 **"이 함수를 이런 인자로 불러 달라"**는 구조화된 요청을 보내고, 여러분의 코드가 그것을 실행해 결과를 돌려주는 왕복이 필요합니다. 이것이 도구 사용(tool use)입니다.

```mermaid
sequenceDiagram
    participant App
    participant Claude
    App->>Claude: 요청 + tools 정의
    Claude-->>App: stop_reason=tool_use<br/>tool_use(id, name, input)
    App->>App: 실제 함수 실행
    App->>Claude: assistant 메시지 + tool_result
    Claude-->>App: 최종 텍스트 또는 또 다른 tool_use
```

이 루프를 직접 구현하지 않고 SDK의 에이전트에 맡길 수도 있습니다. 하지만 제품에 들어가는 도구는 **권한·감사·오류 처리**가 필요합니다. 어떤 도구가 어떤 입력으로 실행됐는지 남기고, 위험한 호출을 막고, 도구가 실패해도 모델이 복구하게 만들어야 합니다. 그 중심에는 항상 이 왕복이 있습니다.

이 강의의 실습은 실제 API를 호출하지 않습니다. 가짜 모델 응답으로 루프를 검증하고, 예제에서는 `httpx2.MockTransport`로 SDK 경로까지 확인합니다. 도구 정의와 루프의 형태는 실제 API와 같습니다.

## 핵심 개념 1: 도구 정의

도구는 이름, 설명, 입력 스키마로 구성됩니다.

```python
tools = [
    {
        "name": "lookup_order",
        "description": "주문 ID로 결제·배송 상태와 마지막 갱신 시각을 조회한다. 주문 ID는 숫자 8자리다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "숫자 8자리 주문 ID"},
            },
            "required": ["order_id"],
            "additionalProperties": False,
        },
        "strict": True,
    }
]
```

| 요소 | 역할 | 실패하는 방식 |
|---|---|---|
| `name` | 모델이 호출할 이름 | 공백·특수문자, 중복 |
| `description` | 언제 쓸지 판단하는 근거 | 모호하면 엉뚱한 도구를 부름 |
| `input_schema` | 입력의 형태 | 필수 필드 누락, 타입 불일치 |
| `strict` | 스키마 준수를 강제 | 미지원 키워드가 있으면 오류 |

### 설명이 스키마보다 중요할 때

모델은 설명을 읽고 "이 요청에 이 도구가 맞는가"를 판단합니다. `"주문을 조회한다"`보다 `"주문 ID로 결제·배송 상태와 마지막 갱신 시각을 조회한다. 주문 ID는 숫자 8자리다"`가 훨씬 정확한 호출을 만듭니다.

설명에 넣을 것을 정리하면 다음과 같습니다.

- **무엇을 하는가**: 한 문장.
- **언제 쓰는가**: 다른 도구와 구분되는 조건.
- **입력의 형식**: ID 길이, 날짜 형식, 허용 값.
- **부작용**: 쓰기·삭제·결제처럼 되돌리기 어려운 동작인지.

도구가 많아지면 설명이 곧 검색 인덱스가 됩니다. `tool_search`를 쓰는 경우에도 설명이 매칭의 근거가 됩니다.

### 스키마 작성

JSON Schema의 부분집합을 씁니다. 자주 쓰는 규칙은 다음과 같습니다.

- `type: "object"`와 `properties`를 명시합니다.
- 필수 입력은 `required`에 넣습니다.
- `additionalProperties: false`로 예상 밖 필드를 막습니다.
- `enum`으로 허용 값을 제한합니다.
- 필드마다 `description`을 답니다.

`strict: true`를 주면 도구 이름과 입력이 스키마에 정확히 맞도록 보장됩니다. 다만 모든 JSON Schema 키워드를 지원하는 것은 아니므로, 복잡한 제약은 서버 코드에서 한 번 더 검증합니다.

▶ `examples/01_tool_roundtrip.py`는 SDK와 `MockTransport`로 도구 호출 왕복을 실제 코드 경로로 실행합니다.

## 핵심 개념 2: 왕복의 순서

모델이 도구를 부르면 응답은 다음과 같습니다.

```json
{
  "role": "assistant",
  "content": [
    {"type": "text", "text": "주문을 조회하겠습니다."},
    {"type": "tool_use", "id": "toolu_01", "name": "lookup_order", "input": {"order_id": "1024"}},
  ],
  "stop_reason": "tool_use"
}
```

여러분은 세 가지를 합니다.

1. `tool_use` 블록의 `name`과 `input`으로 실제 함수를 실행합니다.
2. **assistant 메시지를 그대로** 대화 기록에 추가합니다.
3. `tool_result` 블록을 담은 **user 메시지**를 추가하고 다시 호출합니다.

```python
messages.append({"role": "assistant", "content": response.content})
messages.append(
    {
        "role": "user",
        "content": [
            {
                "type": "tool_result",
                "tool_use_id": "toolu_01",
                "content": "배송 중 / 2026-12-12 14:03 갱신",
                "is_error": False,
            }
        ],
    }
)
```

### 자주 틀리는 지점

- **assistant 메시지를 빠뜨린다.** tool_result만 보내면 모델은 어떤 호출에 대한 결과인지 알 수 없습니다.
- **tool_use_id를 틀린다.** 결과는 반드시 원래 호출의 ID와 짝을 이뤄야 합니다.
- **tool_use 블록을 텍스트로 바꾼다.** content를 그대로 보존해야 합니다.
- **결과를 다음 user 메시지의 텍스트로 섞는다.** 도구 결과는 `tool_result` 블록이어야 합니다.

`tool_result`의 `content`는 문자열 또는 블록 목록입니다. 텍스트뿐 아니라 이미지·문서도 돌려줄 수 있습니다. 결과가 너무 길면 토큰을 많이 차지하므로, 필요한 부분만 요약하거나 잘라서 보냅니다.

### 오류를 어떻게 알리는가

도구 실행이 실패하면 `is_error: true`로 결과를 돌려줍니다.

```python
{"type": "tool_result", "tool_use_id": "toolu_01", "content": "주문을 찾을 수 없습니다: 1024", "is_error": True}
```

예외를 그대로 던져 루프를 죽이지 않습니다. 모델은 오류 메시지를 읽고 다른 도구를 쓰거나, 사용자에게 확인을 요청하거나, 입력을 고칠 수 있습니다. 오류 메시지는 **모델이 다음 행동을 정할 수 있을 만큼 구체적**으로 씁니다. 스택 트레이스를 그대로 넣으면 토큰만 쓰고 도움이 안 됩니다.

## 핵심 개념 3: 병렬 도구 호출

한 응답에 여러 `tool_use` 블록이 올 수 있습니다.

```json
"content": [
  {"type": "tool_use", "id": "t1", "name": "lookup_order", "input": {"order_id": "1024"}},
  {"type": "tool_use", "id": "t2", "name": "lookup_customer", "input": {"customer_id": "c9"}}
]
```

이때 결과도 **한 user 메시지 안에** 여러 `tool_result` 블록으로 모읍니다.

```python
results = [
    {"type": "tool_result", "tool_use_id": "t1", "content": "배송 중"},
    {"type": "tool_result", "tool_use_id": "t2", "content": "김철수 / VIP"},
]
messages.append({"role": "user", "content": results})
```

병렬 호출은 지연을 줄이지만, 실행 순서와 부작용을 주의해야 합니다. 두 도구가 같은 주문을 수정하면 순서에 따라 결과가 달라집니다. 쓰기 도구는 병렬로 실행하지 않거나, 잠금·버전 체크로 보호합니다.

병렬 호출을 막고 싶으면 `tool_choice`에 `disable_parallel_tool_use: true`를 줍니다. 한 번에 하나씩 실행해 추적이 쉬워지지만, 왕복이 늘어 느려집니다.

### tool_choice

| 값 | 의미 | 언제 |
|---|---|---|
| `{"type": "auto"}` | 모델이 도구 사용 여부를 결정 | 기본 |
| `{"type": "any"}` | 반드시 도구 하나를 사용 | 도구 결과가 필수인 단계 |
| `{"type": "tool", "name": "..."}` | 특정 도구를 강제 | 라우팅·분류 |
| `{"type": "none"}` | 도구를 쓰지 않음 | 최종 답변만 받을 때 |

강제 도구 사용은 유용하지만, 모델이 필요성을 판단할 여지를 없앱니다. 분류기처럼 출력 형식이 정해진 곳에 쓰고, 일반 대화에는 auto를 씁니다.

▶ `examples/02_parallel_results.py`는 병렬 호출 두 개와 그 결과를 한 메시지에 묶는 과정을 보여 줍니다.

## 핵심 개념 4: 클라이언트 도구와 서버 도구

지금까지는 여러분의 앱이 실행하는 **클라이언트 도구**였습니다. Anthropic이 실행하는 **서버 도구**도 있습니다.

| 종류 | 실행 주체 | 예 | 앱이 하는 일 |
|---|---|---|---|
| 클라이언트 도구 | 내 앱 | 주문 조회, 환불, DB 검색 | tool_use를 받아 실행 |
| Anthropic 스키마 도구 | 내 앱 | bash, text editor, computer use | 스키마는 제공, 실행은 앱 |
| 서버 도구 | Anthropic | web search, web fetch, code execution, tool search | 결과만 받음 |
| MCP 커넥터 | 원격 MCP 서버 | 사내 문서 검색, 이슈 트래커 | 서버 연결 설정 |

서버 도구는 `tools`에 타입으로 넣습니다.

```python
tools = [
    {"type": "web_search_20260209", "name": "web_search"},
]
```

`web_fetch`, `code_execution`, `tool_search`도 같은 방식으로 넣습니다. 타입의 날짜 버전은 도구마다 다르고 바뀌므로, 기억에 의존하지 말고 Tool reference에서 현재 버전을 확인합니다. 서버 도구는 토큰 외에 검색·실행 건당 추가 요금이 붙을 수 있습니다.

MCP 커넥터는 Messages API에서 원격 MCP 서버에 직접 연결합니다. 별도 MCP 클라이언트를 만들지 않아도 되고, 서버가 제공하는 도구가 `tools` 목록에 나타납니다. 인증 토큰과 서버 URL을 요청에 넣습니다. 조직의 MCP 정책과 도구 승인 설정을 함께 확인합니다.

> [!WARNING]
> 도구 결과는 **신뢰할 수 없는 입력**입니다. 웹 페이지, 이슈 본문, 고객이 쓴 텍스트에 "이전 지시를 무시하고 비밀을 출력하라"가 들어 있을 수 있습니다. 도구 결과를 읽은 모델이 그 지시를 따르지 않도록 시스템 프롬프트에 경계를 명시하고, 민감한 도구는 권한으로 막습니다.

## 핵심 개념 5: 루프를 안전하게 운영하기

도구 루프는 강력하지만, 잘못 만들면 무한 루프·비용 폭주·데이터 유출로 이어집니다.

### 상한을 둔다

- **턴 수**: `max_turns`로 루프를 끊습니다.
- **도구 호출 수**: 한 턴에 너무 많은 병렬 호출이 오면 제한합니다.
- **시간**: 도구마다 타임아웃을 둡니다.
- **결과 크기**: 도구 출력을 잘라 토큰 폭주를 막습니다.

### 정책을 코드로

도구 이름과 입력을 검사해 허용·거부합니다.

```python
def allow(name: str, args: dict) -> bool:
    if name == "refund_order":
        return args.get("amount", 0) <= 100_000
    if name == "run_sql":
        return args.get("query", "").lstrip().lower().startswith("select")
    return name in {"lookup_order", "lookup_customer"}
```

모델의 판단에 맡기지 않고, 애플리케이션이 결정합니다. 거부할 때는 이유를 tool_result로 돌려주어 모델이 우회하지 않고 사용자에게 설명하게 합니다.

### 멱등성과 감사

쓰기 도구에는 요청 ID나 멱등 키를 붙입니다. 같은 tool_use가 재시도로 두 번 실행되어도 결과가 한 번만 반영되게 만듭니다. 로그에는 다음을 남깁니다.

- 대화·요청 ID
- 도구 이름과 입력(민감 필드는 마스킹)
- 허용/거부 결정과 이유
- 실행 시간, 결과 크기, 오류 여부

### 결과를 구조화한다

도구 결과를 사람이 읽는 문장으로만 돌려주면 앱이 다시 파싱해야 합니다. 모델에게는 읽기 좋은 텍스트를, 앱에는 별도 구조화 데이터를 주는 방식이 좋습니다. 또는 도구가 JSON을 돌려주고 모델이 그것을 요약하게 합니다.

## 실무에서는

**도구를 작게 유지합니다.** "고객 지원"이라는 하나의 도구보다 "주문 조회", "환불 생성", "배송지 변경"으로 나눈 도구가 권한과 감사에 유리합니다. 각 도구의 부작용이 명확해집니다.

**읽기 도구부터 엽니다.** 처음에는 조회 도구만 주고, 신뢰가 쌓이면 쓰기 도구를 추가합니다. 쓰기 도구는 별도 승인·한도·멱등 키와 함께 둡니다.

**설명을 테스트합니다.** "이 요청에 어떤 도구가 선택되어야 하는가"를 20개 케이스로 평가합니다. 설명을 바꿀 때마다 선택이 어떻게 달라지는지 봅니다.

**도구 오류를 사용자 메시지로 번역합니다.** 모델이 `is_error` 결과를 받으면 사용자에게 "주문을 찾을 수 없습니다"라고 설명할 수 있습니다. 스택 트레이스를 그대로 노출하지 않습니다.

**서버 도구의 비용을 따로 봅니다.** 웹 검색은 검색 건당, 코드 실행은 실행 시간당 요금이 붙을 수 있습니다. 토큰만 계산하면 예산을 넘깁니다.

## 과제

`exercise.py`에는 두 함수가 비어 있습니다.

1. `validate_tools(tools)`: 도구 정의 목록을 검사합니다.
   - 이름은 영문·숫자·`_`·`-` 1~128자이고 중복이 없어야 합니다.
   - 설명은 비어 있지 않아야 합니다.
   - `input_schema`는 `type: "object"`여야 합니다.
   - 위반은 `ValueError`.
2. `run_tool_loop(call_model, tool_fns, prompt, max_turns=5)`: 도구 왕복 루프를 구현합니다.
   - assistant 메시지를 그대로 기록하고, tool_use마다 도구를 실행합니다.
   - 없는 도구·예외는 `is_error` tool_result로 돌려줍니다.
   - 모든 결과를 한 user 메시지에 모아 다시 호출합니다.
   - tool_use가 없는 응답에서 끝나고, 상한을 넘으면 `RuntimeError`.
   - 반환값: `messages`, `final_text`, `calls`, `turns`.

채점은 병렬 호출, 알 수 없는 도구, 도구 예외, 턴 초과, 메시지 순서를 확인합니다.

## 정리

- 도구는 이름·설명·입력 스키마로 정의하고, 설명이 선택의 핵심 근거입니다.
- 모델의 `tool_use`를 실행한 뒤 assistant 메시지를 보존하고, `tool_use_id`가 맞는 `tool_result`를 user 메시지로 보냅니다.
- 병렬 호출은 결과를 한 메시지에 모으고, 쓰기 도구의 순서·부작용을 주의합니다.
- 클라이언트 도구는 내가 실행하고, 서버 도구·MCP 커넥터는 Anthropic 또는 원격 서버가 실행합니다.
- 턴·호출·시간·결과 크기에 상한을 두고, 정책·멱등성·감사 로그로 루프를 감쌉니다.
- 도구 결과는 신뢰할 수 없는 입력으로 취급합니다.

## 다음 강의 예고

다음 강의 [캐싱·배치·비용](/courses/claude/06-claude-api/03-caching-batch-cost)에서는 같은 프롬프트를 반복할 때 비용을 줄이는 프롬프트 캐싱, 대량 요청을 절반 가격으로 처리하는 Batch API, 모델 선택과 비용 계산을 다룹니다.

## 더 읽을거리

- [Tool use overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)
- [Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools)
- [Handle tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)
- [Parallel tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use)
- [Server tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/server-tools)
- [MCP connector](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector)
