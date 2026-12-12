---
title: "LLM SDK: 스트리밍·도구 호출·구조화 출력"
summary: "Anthropic·OpenAI SDK의 메시지 형식과 스트리밍, 도구 호출 루프, JSON Schema 기반 구조화 출력, 비동기 대량 호출을 다룹니다. 실행 예제는 hublab의 결정적 Mock으로 네트워크 없이 동작합니다."
duration: 65
level: 중급
tags: [python, llm, anthropic, openai, tool-calling, streaming, structured-output]
requiresKey: false
objectives:
  - LLM 메시지 형식과 시스템 프롬프트·대화 기록의 역할을 설명할 수 있다
  - 스트리밍 응답을 소비하고 종료 이유·사용량을 해석할 수 있다
  - 도구 호출 루프를 구현하고 도구 결과를 대화에 연결할 수 있다
  - JSON Schema와 Pydantic으로 구조화 출력을 검증할 수 있다
  - 동시성 제한과 재시도를 갖춘 비동기 대량 호출을 설계할 수 있다
---

## 왜 필요한가요?

LLM을 호출하는 코드는 `client.messages.create()` 한 줄로 시작하지만, 제품에 넣는 순간 고려할 것이 늘어납니다. 응답이 길면 사용자는 빈 화면을 보게 되고, 모델이 도구를 호출하면 그 결과를 다시 대화에 넣어야 하며, JSON으로 받은 출력은 깨질 수 있습니다. 대량 호출에서는 속도 제한과 비용이 문제가 됩니다.

SDK는 HTTP 요청을 감싸 재시도·스트리밍·도구 스키마·타입을 제공합니다. 하지만 **대화 상태와 도구 실행은 애플리케이션이 소유**합니다. 모델은 "이 도구를 이 인자로 불러 달라"고 요청할 뿐, 실제 실행과 권한 검사는 내 코드가 합니다.

이 강의는 다음 네 가지를 다룹니다.

1. 메시지 형식과 스트리밍
2. 도구 호출 루프
3. 구조화 출력과 검증
4. 비동기 대량 호출과 비용·속도 제한

실행 예제는 `hublab`의 `llm`을 사용하고 모든 호출에 `mock=`을 명시합니다. API 키가 없어도 같은 결과가 나오고, 실제 모델 없이도 대화 흐름과 검증 로직을 테스트할 수 있습니다.

## 핵심 개념 1: 메시지와 시스템 프롬프트

Anthropic Messages API는 시스템 프롬프트를 `system` 인자로 분리하고, 대화는 `messages` 리스트로 보냅니다.

```python
from anthropic import Anthropic

client = Anthropic()
response = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=512,
    system="너는 주문 상담원이다. 확인되지 않은 사실은 추측하지 않는다.",
    messages=[
        {"role": "user", "content": "ORD-100 주문 상태를 알려 줘"},
    ],
)
for block in response.content:
    if block.type == "text":
        print(block.text)
print(response.stop_reason, response.usage)
```

OpenAI 계열 SDK는 시스템 역할을 메시지로 넣는 경우가 많습니다.

```python
from openai import OpenAI

client = OpenAI()
response = client.chat.completions.create(
    model="gpt-5-mini",
    messages=[
        {"role": "system", "content": "너는 주문 상담원이다."},
        {"role": "user", "content": "ORD-100 주문 상태를 알려 줘"},
    ],
)
print(response.choices[0].message.content)
```

- 모델 이름과 API 형태는 SDK·버전마다 다릅니다. 설치된 SDK 문서를 확인합니다.
- `system`은 역할·말투·금지 사항을 정합니다. 사용자 입력과 분리해 프롬프트 인젝션 위험을 줄입니다.
- 대화 기록은 **내가 관리**합니다. 이전 응답을 `assistant` 메시지로 붙여야 맥락이 이어집니다.
- `max_tokens`는 출력 상한입니다. 너무 작으면 문장이 잘리고 `stop_reason="max_tokens"`가 됩니다.
- `usage`의 입력·출력 토큰으로 비용을 추정합니다.

### hublab으로 같은 흐름 연습

```python
from hublab import llm

r = llm.chat(
    "ORD-100 주문 상태를 알려 줘",
    system="너는 주문 상담원이다.",
    mock="ORD-100은 배송 중입니다.",
)
print(r.text, r.stop_reason, r.usage)
```

`hublab`은 Anthropic 형식을 따르는 얇은 래퍼입니다. `mock=`을 주면 실제 키가 있어도 그 응답을 사용합니다. Mock 모드에서는 네트워크를 호출하지 않습니다.

## 핵심 개념 2: 스트리밍

긴 응답을 한 번에 기다리면 체감 지연이 큽니다. 스트리밍은 조각을 도착하는 대로 보여 줍니다.

```python
with client.messages.stream(
    model="claude-haiku-5-5",
    max_tokens=512,
    messages=[{"role": "user", "content": "환불 정책을 세 문장으로 요약해 줘"}],
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
```

- `text_stream`은 텍스트 조각을 순서대로 줍니다.
- 스트림이 끝난 뒤 최종 메시지와 사용량을 확인할 수 있습니다.
- 도구 호출·구조화 출력과 스트리밍을 함께 쓰면 조각이 JSON 일부일 수 있습니다. 완성된 뒤 파싱합니다.
- 클라이언트 연결이 끊기면 스트림을 닫아 자원을 해제합니다.
- 웹에서는 SSE나 WebSocket으로 브라우저에 전달합니다. 중간에 실패하면 이미 보낸 내용과 재시도 정책을 정해야 합니다.

```python
for piece in llm.stream("환불 정책을 요약해 줘", mock="환불은 7일 이내에 가능합니다."):
    print(piece, end="", flush=True)
```

> [!TIP]
> 스트리밍은 첫 토큰까지의 시간을 줄이지만 전체 생성 시간을 줄이지는 않습니다. 사용자 경험 지표는 "첫 토큰 지연"과 "전체 완료 시간"을 나눠 봅니다.

## 핵심 개념 3: 도구 호출

도구 호출은 모델이 외부 함수를 실행하도록 요청하는 방식입니다. 모델은 함수를 직접 실행하지 않습니다.

1. 도구 이름·설명·입력 스키마를 요청에 넣습니다.
2. 모델이 `tool_use` 블록으로 도구 이름과 인자를 반환합니다.
3. 애플리케이션이 도구를 실행하고 결과를 `tool_result`로 대화에 붙입니다.
4. 모델이 결과를 바탕으로 최종 답을 생성합니다.

```mermaid
sequenceDiagram
    participant A as 애플리케이션
    participant M as 모델
    participant T as 도구
    A->>M: 질문 + 도구 스키마
    M-->>A: tool_use(order_id)
    A->>T: lookup_order(order_id)
    T-->>A: 주문 상태
    A->>M: tool_result + 대화 기록
    M-->>A: 최종 답변
```

도구 스키마는 JSON Schema로 정의합니다.

```python
TOOLS = [
    {
        "name": "lookup_order",
        "description": "주문 ID로 주문 상태를 조회한다",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    }
]
```

루프를 구현합니다.

```python
def run_agent(question: str, max_steps: int = 4) -> dict:
    messages = [{"role": "user", "content": question}]
    trace = []
    for _ in range(max_steps):
        response = llm.chat(messages, tools=TOOLS, mock=[...])
        messages.append(response.to_message())
        if not response.tool_calls:
            return {"answer": response.text, "trace": trace}
        for call in response.tool_calls:
            result = lookup_order(**call.input)
            trace.append({"name": call.name, "input": call.input})
            messages.append(llm.tool_result(call, result))
    raise RuntimeError("도구 호출 상한을 넘었습니다")
```

- `max_steps`로 무한 루프를 막습니다.
- 도구 입력을 검증합니다. 모델이 없는 필드를 넣거나 타입을 틀릴 수 있습니다.
- 도구 실행 권한을 확인합니다. 읽기 도구와 쓰기 도구를 분리하고, 결제·삭제는 승인 절차를 둡니다.
- 도구 결과는 간결하게 요약합니다. 원본 전체를 넣으면 토큰이 낭비됩니다.
- 도구 실행이 실패하면 `is_error=True`로 결과를 보내 모델이 대안을 선택하게 합니다.
- 같은 도구를 여러 번 호출할 수 있으므로 멱등성을 고려합니다.

> [!WARNING]
> 모델이 요청한 도구를 그대로 실행하지 마세요. 허용 목록, 인자 검증, 사용자 권한, 감사 로그를 거쳐야 합니다. 프롬프트 인젝션으로 민감한 도구가 호출될 수 있습니다.

## 핵심 개념 4: 구조화 출력

자유 텍스트를 정규식으로 파싱하는 것은 취약합니다. JSON Schema를 주고 구조화된 값을 받습니다.

```python
SCHEMA = {
    "type": "object",
    "properties": {
        "order_id": {"type": "string"},
        "category": {"type": "string", "enum": ["refund", "shipping", "other"]},
        "urgency": {"type": "string", "enum": ["low", "high"]},
    },
    "required": ["order_id", "category", "urgency"],
}

response = llm.chat(
    "ORD-100 환불을 빨리 처리해 주세요",
    json_schema=SCHEMA,
    mock={"data": {"order_id": "ORD-100", "category": "refund", "urgency": "high"}},
)
print(response.data)
```

`hublab`은 스키마가 있으면 `response.data`에 dict를 넣습니다. 실제 SDK에서는 도구 호출이나 `response_format`으로 구현합니다. 어느 쪽이든 **받은 값을 다시 검증**합니다.

```python
from pydantic import BaseModel, Field
from typing import Literal

class Ticket(BaseModel):
    order_id: str = Field(pattern=r"^ORD-\d+$")
    category: Literal["refund", "shipping", "other"]
    urgency: Literal["low", "high"]

ticket = Ticket.model_validate(response.data)
```

- 스키마는 모델에 대한 지시이지 보장이 아닙니다. 필수 필드 누락·타입 불일치가 생길 수 있습니다.
- 검증 실패 시 오류를 모델에 다시 보내 수정을 요청하거나, 기본값·수동 검토로 보냅니다.
- `enum`으로 허용 값을 제한하면 후속 분기가 단순해집니다.
- 날짜·금액은 문자열보다 명시적 형식과 범위 검증을 둡니다.
- 구조화 출력과 스트리밍을 함께 쓸 때는 완성된 JSON만 파싱합니다.

## 핵심 개념 5: 비동기 대량 호출

수백 개 문서를 요약하거나 분류할 때 순차 호출은 느립니다. 동시에 호출하되 한도를 지켜야 합니다.

```python
import asyncio

async def summarize(text: str, semaphore: asyncio.Semaphore) -> str:
    async with semaphore:
        response = await asyncio.to_thread(
            llm.chat,
            text,
            system="한 문장으로 요약한다",
            mock="요약 결과",
        )
        return response.text

async def summarize_all(texts: list[str], concurrency: int = 5) -> list[str]:
    semaphore = asyncio.Semaphore(concurrency)
    return await asyncio.gather(*(summarize(text, semaphore) for text in texts))
```

- SDK가 비동기 클라이언트를 제공하면 `to_thread` 대신 그것을 씁니다.
- 세마포어로 동시 요청 수를 제한합니다. 제공자의 분당 요청·토큰 한도를 확인합니다.
- 429와 5xx는 지수 백오프로 재시도하고, 4xx 입력 오류는 재시도하지 않습니다.
- 결과 순서를 입력과 맞춥니다. `gather`는 순서를 보존합니다.
- 부분 실패를 허용하려면 `return_exceptions=True`로 받아 재처리 큐에 넣습니다.
- 비용을 추정합니다. 입력 토큰·출력 토큰·재시도 횟수를 기록합니다.

### 배치와 캐시

- 같은 시스템 프롬프트를 반복하면 제공자의 프롬프트 캐시를 고려합니다.
- 대량 작업은 제공자의 배치 API가 더 저렴할 수 있습니다. 지연 시간 요구와 비교합니다.
- 동일 입력의 결과를 캐시하되 개인정보·최신성을 확인합니다.
- 토큰 수를 미리 세어 예산을 정합니다. `tiktoken`은 오프라인에서도 사용할 수 있습니다.

## 핵심 개념 6: 오류·비용·보안

### 오류 처리

- 네트워크 오류·타임아웃·429·5xx는 재시도 대상입니다.
- 잘못된 요청·컨텍스트 초과·콘텐츠 정책 위반은 재시도해도 같습니다.
- 스트리밍 중 실패는 이미 사용자에게 보낸 내용을 고려합니다.
- 도구 실행 실패는 모델에 오류 결과를 돌려주어 대안을 찾게 합니다.

### 비용

- 입력 토큰이 길수록 비용이 커집니다. 대화 기록을 무한히 붙이지 말고 요약·검색으로 줄입니다.
- 출력 상한 `max_tokens`를 업무에 맞게 설정합니다.
- 재시도와 도구 호출도 비용입니다. 실패율·평균 토큰·호출 수를 메트릭으로 봅니다.

### 보안

- 시스템 프롬프트에 비밀 키를 넣지 않습니다.
- 사용자 입력과 도구 결과를 신뢰하지 않습니다. 프롬프트 인젝션은 도구 권한으로 막습니다.
- 로그에 전체 프롬프트를 남기면 개인정보가 저장됩니다. 마스킹·보존 기간을 정합니다.
- 모델 출력을 그대로 SQL·셸·HTML에 넣지 않습니다. 검증·이스케이프합니다.

## 핵심 개념 7: Mock으로 테스트하기

LLM 테스트는 모델의 창의성 때문에 불안정해지기 쉽습니다. 채점과 단위 테스트는 **내 코드의 구조**를 검증해야 합니다.

```python
def test_tool_loop_calls_lookup():
    answer = run_agent("ORD-100 상태 알려 줘")
    assert answer["trace"] == [{"name": "lookup_order", "input": {"order_id": "ORD-100"}}]
    assert "배송 중" in answer["answer"]
```

- `mock=`으로 도구 호출과 최종 답을 고정합니다.
- 검증 대상은 도구가 실행됐는지, 인자가 맞는지, 메시지 순서가 맞는지, 구조화 출력이 스키마를 통과하는지입니다.
- 실제 모델의 품질 평가는 별도의 평가 세트와 사람 검토로 합니다.
- Mock이 실제 응답 형식과 어긋나지 않도록 SDK 응답 구조를 주기적으로 확인합니다.

▶ 오른쪽 IDE의 examples/02_tool_loop.py 를 실행해 보세요.

## 실무에서는

**대화 상태를 명시적으로 관리합니다.** 세션 저장소에 메시지 기록을 두고, 길이 제한·요약·삭제 정책을 정합니다. 모든 요청에 전체 기록을 붙이면 비용이 선형으로 늘어납니다.

**도구를 작게 나눕니다.** 하나의 거대한 도구보다 읽기·조회·생성 도구를 분리합니다. 설명과 입력 스키마를 명확히 쓰면 모델이 올바르게 선택할 확률이 높아집니다.

**구조화 출력은 검증 후 사용합니다.** LLM이 만든 JSON을 그대로 DB에 넣지 않습니다. Pydantic·JSON Schema·도메인 규칙을 통과한 값만 저장합니다.

**관측성을 갖춥니다.** 요청 ID, 모델, 토큰, 지연, 재시도, 도구 호출 수, 검증 실패율을 기록합니다. 품질과 비용을 함께 봅니다.

**모델 교체를 격리합니다.** SDK 호출을 어댑터로 감싸고, 애플리케이션은 `complete(messages, tools)` 같은 포트에 의존하게 합니다. 모델·제공자 교체가 비즈니스 로직을 흔들지 않게 합니다.

**흔한 실수**를 정리합니다.

- 시스템 프롬프트와 사용자 입력을 구분하지 않습니다.
- 도구 결과를 대화에 붙이지 않고 다시 질문합니다.
- 도구 호출 상한 없이 무한 루프를 돌립니다.
- 모델이 준 JSON을 검증 없이 저장합니다.
- 429를 즉시 재시도해 한도를 더 악화시킵니다.
- 대화 기록을 무한히 누적합니다.
- 프롬프트·응답을 그대로 로그에 남깁니다.
- Mock 테스트를 실제 모델 품질 평가로 착각합니다.

## 정리

- 메시지 형식과 시스템 프롬프트를 이해하고, 대화 기록은 애플리케이션이 관리합니다.
- 스트리밍은 첫 토큰 지연을 줄이고, 종료 이유·사용량을 함께 봅니다.
- 도구 호출은 스키마 → tool_use → 실행 → tool_result → 최종 답의 루프입니다.
- 구조화 출력은 JSON Schema와 Pydantic으로 검증한 뒤 사용합니다.
- 비동기 대량 호출은 세마포어·재시도·비용 추적으로 설계합니다.
- Mock으로 내 코드의 흐름을 테스트하고, 실제 품질은 별도 평가로 확인합니다.

## 다음 강의 예고

다음 강의 [데이터 앱과 노트북](/courses/python/11-ai-ml-libraries/04-data-apps)에서는 분석 결과를 Jupyter·marimo·Streamlit·Gradio로 전달하는 방법과 재현성·캐시·배포를 다룹니다. 이 강의에서 만든 LLM 요약을 앱의 한 기능으로 붙이는 관점도 이어집니다.

## 더 읽을거리

- [Anthropic API 문서](https://docs.anthropic.com/)
- [Anthropic — Tool use](https://docs.anthropic.com/en/docs/build-with-claude/tool-use)
- [OpenAI API 문서](https://platform.openai.com/docs/)
- [OpenAI — Structured Outputs](https://platform.openai.com/docs/guides/structured-outputs)
- [Pydantic 문서](https://docs.pydantic.dev/)
- [OWASP — LLM Top 10](https://owasp.org/www-project-top-10-for-large-language-model-applications/)
