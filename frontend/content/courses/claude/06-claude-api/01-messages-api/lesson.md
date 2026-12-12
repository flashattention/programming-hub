---
title: "Messages API"
summary: "Claude API의 기본인 Messages API를 다룹니다. 요청 본문의 구조와 무상태 대화, 텍스트·이미지·문서 블록, stop_reason과 usage를 읽는 법, 스트리밍과 토큰 계산을 익힌 뒤 가짜 응답으로 요청·응답 파이프라인을 직접 구현합니다."
duration: 55
level: 중급
tags: [claude-api, messages-api, streaming, multimodal, tokens]
requiresKey: false
objectives:
  - Messages API 요청의 필수 필드와 무상태 대화의 원리를 설명할 수 있다
  - 텍스트·이미지·문서 콘텐츠 블록을 구성해 멀티모달 요청을 만들 수 있다
  - stop_reason과 usage를 읽어 완료·중단·비용을 판정할 수 있다
  - 스트리밍 이벤트의 순서와 델타 누적 방법을 설명할 수 있다
  - 토큰 사용량을 계산하고 요청·응답 파이프라인을 구현할 수 있다
---

## 왜 필요한가요?

[Agent SDK](/courses/claude/05-automation/04-agent-sdk)는 Claude Code의 루프를 통째로 가져다 썼습니다. 편리하지만, 내 제품에 Claude를 넣을 때 항상 그 무게가 필요한 것은 아닙니다. 고객 문의를 세 줄로 요약하고, 청구서 PDF에서 금액을 뽑고, 리뷰 문장의 감성을 분류하는 일은 에이전트 루프 없이 **한 번의 모델 호출**로 충분합니다. 이때 쓰는 것이 Messages API입니다.

```mermaid
flowchart LR
    A[내 애플리케이션] -->|POST /v1/messages| B[Claude API]
    B -->|message + usage| A
    A --> C[저장 · 표시 · 다음 단계]
    A -. 대화를 이어가려면<br/>이전 메시지를 다시 보냄 .-> B
```

Messages API를 이해하지 못하면 세 가지에서 막힙니다.

- **대화가 기억나지 않는다.** API는 상태를 저장하지 않습니다. 이전 대화를 매번 다시 보내야 합니다.
- **응답이 왜 짧은지 모른다.** `stop_reason`이 `max_tokens`인데 "모델이 답을 모른다"고 오해합니다.
- **비용이 예상과 다르다.** 매 호출마다 전체 대화 이력을 다시 보내므로 입력 토큰이 누적됩니다.

이 강의는 요청과 응답의 계약을 정확히 익히고, 마지막에 가짜 HTTP 응답으로 오프라인에서도 도는 파이프라인을 만듭니다. 실제 키 없이 SDK 코드를 그대로 실행하는 방법도 함께 배웁니다.

## 핵심 개념 1: 요청의 구조

가장 단순한 요청은 다음과 같습니다.

```python
import anthropic

client = anthropic.Anthropic()  # ANTHROPIC_API_KEY 환경 변수를 읽는다

response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    system="너는 한국어로 간결하게 답하는 고객지원 도우미다.",
    messages=[
        {"role": "user", "content": "주문 1024 배송이 아직 안 왔어요."},
    ],
)
print(response.content[0].text)
```

필수 필드는 세 가지입니다.

| 필드 | 의미 | 주의 |
|---|---|---|
| `model` | 사용할 모델 ID | 현재 모델은 `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5` 등 |
| `max_tokens` | 이번 호출에서 생성할 최대 토큰 | 응답이 여기서 잘리면 `stop_reason`이 `max_tokens` |
| `messages` | 역할과 내용의 목록 | `user`와 `assistant`가 번갈아 오는 것이 기본 |

`system`은 최상위 필드입니다. 메시지 목록 안에 `system` 역할을 넣는 것이 아니라, 대화 밖의 지시로 전달합니다. 모델의 역할, 출력 형식, 금지 사항처럼 매 호출에 반복할 내용을 둡니다.

### 무상태 대화

API는 이전 요청을 기억하지 않습니다. 두 번째 턴을 보낼 때는 첫 번째 대화를 함께 보냅니다.

```python
messages = [
    {"role": "user", "content": "주문 1024 배송이 아직 안 왔어요."},
    {"role": "assistant", "content": "주문 상태를 확인해 드릴게요. 주문 번호를 알려 주세요."},
    {"role": "user", "content": "1024입니다."},
]
response = client.messages.create(model="claude-sonnet-5-5", max_tokens=512, messages=messages)
```

이 구조 때문에 **대화가 길어질수록 입력 토큰이 늘어납니다.** 10턴짜리 대화의 10번째 호출은 앞선 9턴을 모두 다시 읽습니다. 비용을 줄이려면 대화를 요약하거나, 긴 문서는 프롬프트 캐싱([캐싱·배치·비용](/courses/claude/06-claude-api/03-caching-batch-cost))을 씁니다.

연속된 같은 역할의 메시지는 API가 하나로 합칩니다. `user` 메시지를 두 개 붙여 보내도 모델은 한 턴으로 봅니다. 반대로 `assistant` 메시지로 끝내면 그 내용을 이어서 생성합니다(프리필). 다만 최신 모델 중에는 프리필을 지원하지 않아 400 오류를 내는 경우가 있으므로, 특정 모델에 의존한 프리필은 피하고 출력 형식은 구조화 출력으로 강제하는 편이 안전합니다.

> [!NOTE]
> 한 요청에 넣을 수 있는 메시지는 최대 100,000개입니다. 실무에서 이 한도에 닿을 일은 드물지만, 대화를 무한정 쌓지 말고 요약·절단 정책을 두라는 신호로 읽습니다.

### 응답의 구조

응답은 `message` 객체입니다.

```json
{
  "id": "msg_01...",
  "type": "message",
  "role": "assistant",
  "model": "claude-sonnet-5-5",
  "content": [{"type": "text", "text": "주문 1024는 현재 배송 중입니다."}],
  "stop_reason": "end_turn",
  "stop_sequence": null,
  "usage": {"input_tokens": 42, "output_tokens": 18}
}
```

`content`는 블록의 목록입니다. 텍스트만 있는 응답도 `[{"type": "text", ...}]` 형태입니다. 도구를 쓰면 `tool_use` 블록, 사고를 쓰면 `thinking` 블록이 섞입니다. `content[0].text`에 의존하면 도구 호출이나 사고 블록이 앞에 올 때 깨집니다. **타입이 `text`인 블록을 모아야 합니다.**

## 핵심 개념 2: 콘텐츠 블록과 멀티모달

`content`에는 문자열을 줄 수도 있고, 블록 목록을 줄 수도 있습니다. 문자열은 텍스트 블록 하나의 축약입니다.

```python
{"role": "user", "content": "안녕하세요"}
# 위와 아래는 같다
{"role": "user", "content": [{"type": "text", "text": "안녕하세요"}]}
```

### 이미지

이미지는 base64, URL, 파일 ID 중 하나로 보냅니다.

```python
{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": png_b64}}
{"type": "image", "source": {"type": "url", "url": "https://example.com/receipt.png"}}
```

지원 미디어 타입은 `image/jpeg`, `image/png`, `image/gif`, `image/webp`입니다. 큰 이미지는 서버가 기본적으로 줄이지만, 글자를 읽어야 하는 영수증·스크린샷은 너무 작게 줄이면 정확도가 떨어집니다. 필요한 영역을 잘라 보내는 편이 낫습니다. 이미지 크기 제한을 넘으면 400 오류가 나므로, 업로드 전에 검증합니다.

### 문서(PDF)

PDF는 `document` 블록으로 보냅니다. base64 PDF, URL PDF, 일반 텍스트를 지원합니다.

```python
{"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": pdf_b64}}
{"type": "document", "source": {"type": "url", "url": "https://example.com/invoice.pdf"}}
```

PDF는 페이지 이미지와 텍스트가 함께 처리되므로, 표·도장·서명처럼 텍스트 추출이 어려운 요소를 읽는 데 강합니다. 대신 토큰을 많이 씁니다. 수십 페이지짜리 문서를 매 요청에 넣으면 비용이 빠르게 늘어납니다.

### 여러 블록을 한 메시지에

```python
content = [
    {"type": "text", "text": "이 영수증의 총액과 날짜를 뽑아 줘."},
    {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": png_b64}},
]
```

블록의 순서가 곧 모델이 읽는 순서입니다. 지시를 먼저 두고 자료를 뒤에 두는 구성이 일반적입니다.

▶ 오른쪽 IDE의 `examples/01_request_response.py`를 실행해 보세요. `httpx2.MockTransport`로 가짜 응답을 주입해 실제 SDK 코드를 네트워크 없이 실행합니다.

▶ `examples/02_multimodal.py`는 작은 PNG를 base64로 만들어 이미지 블록을 구성하고, 서버에 도착한 블록을 검증합니다.

## 핵심 개념 3: stop_reason과 usage 읽기

### stop_reason

응답이 왜 끝났는지 알려 줍니다.

| 값 | 의미 | 대응 |
|---|---|---|
| `end_turn` | 모델이 답을 마침 | 정상 |
| `max_tokens` | 출력 한도에 걸림 | `max_tokens`를 늘리거나 답을 나눔 |
| `stop_sequence` | 지정한 문자열을 만남 | 의도한 것이면 정상 |
| `tool_use` | 도구 호출을 기다림 | 도구를 실행하고 결과를 보냄 |
| `pause_turn` | 서버 도구 실행이 길어 잠시 멈춤 | 같은 요청을 이어서 보냄 |
| `refusal` | 안전 정책상 거절 | 사용자에게 설명, 우회 요청 금지 |

`max_tokens`는 특히 자주 놓칩니다. 응답이 문장 중간에 끊겼는데 오류가 없으면 이 값부터 확인합니다. `max_tokens`는 **이번 호출의 출력**에만 적용됩니다. 서버 도구를 쓰는 요청은 모델을 여러 번 호출할 수 있어 `usage.output_tokens`가 `max_tokens`를 넘을 수 있습니다.

### usage

`usage`에는 네 가지 입력 관련 값이 올 수 있습니다.

| 필드 | 의미 |
|---|---|
| `input_tokens` | 마지막 캐시 지점 **이후**의 입력 토큰 |
| `cache_creation_input_tokens` | 이번에 캐시에 쓴 토큰 |
| `cache_read_input_tokens` | 캐시에서 읽은 토큰 |
| `output_tokens` | 생성한 토큰 |

캐시를 쓰지 않으면 `input_tokens`가 전체 입력입니다. 캐시를 쓰면 전체 입력은 세 값의 합입니다. `input_tokens`만 보고 비용을 계산하면 캐시 사용 시 과소평가합니다.

```text
전체 입력 토큰 = input_tokens + cache_creation_input_tokens + cache_read_input_tokens
```

▶ `examples/03_usage_accounting.py`는 캐시 필드가 섞인 응답에서 전체 입력 토큰과 호출별 비용을 계산합니다.

### 토큰을 미리 세기

요청을 보내기 전에 입력 토큰을 알고 싶으면 count tokens 엔드포인트를 씁니다.

```python
count = client.messages.count_tokens(
    model="claude-sonnet-5-5",
    system="너는 간결하게 답한다.",
    messages=[{"role": "user", "content": "주문 1024 상태를 알려 줘"}],
)
print(count.input_tokens)
```

이 값은 해당 모델의 토크나이저 기준 입력 토큰입니다. 출력 토큰은 미리 알 수 없으므로 `max_tokens`로 상한을 둡니다. 현재 모델의 컨텍스트 윈도우는 100만 토큰, 동기 Messages API의 최대 출력은 128K 토큰입니다. 숫자는 모델·플랫폼·베타 헤더에 따라 달라지므로 코드에 하드코딩하기보다 모델 문서를 확인합니다.

## 핵심 개념 4: 스트리밍

긴 응답을 기다리는 동안 아무것도 보여 주지 않으면 사용자는 멈춘 줄 압니다. 스트리밍은 토큰이 생성되는 대로 전달합니다.

```python
with client.messages.stream(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    messages=[{"role": "user", "content": "재귀를 설명해 줘"}],
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
```

SDK의 `stream()`은 이벤트를 누적해 최종 메시지도 돌려줍니다. `stream.get_final_message()`로 usage와 stop_reason을 확인할 수 있습니다. 원시 SSE를 직접 다룬다면 이벤트 순서를 알아야 합니다.

```mermaid
sequenceDiagram
    participant App
    participant API
    App->>API: POST /v1/messages (stream=true)
    API-->>App: message_start
    API-->>App: content_block_start (text)
    API-->>App: content_block_delta (text_delta) × N
    API-->>App: content_block_stop
    API-->>App: message_delta (stop_reason, usage)
    API-->>App: message_stop
```

| 이벤트 | 내용 |
|---|---|
| `message_start` | 빈 메시지와 초기 usage |
| `content_block_start` | 블록 종류(텍스트·도구·사고) |
| `content_block_delta` | `text_delta`, `input_json_delta`, `thinking_delta` 등 |
| `content_block_stop` | 블록 종료 |
| `message_delta` | 최종 stop_reason과 출력 usage |
| `message_stop` | 스트림 종료 |

델타를 이어 붙일 때 `text_delta`만 골라야 합니다. 도구 입력은 `input_json_delta`로 조각조각 오고, 사고는 `thinking_delta`로 옵니다. 이들을 한 문자열에 섞으면 JSON이 깨집니다.

> [!TIP]
> 스트리밍은 첫 토큰까지의 시간을 줄이는 기술이지, 전체 비용을 줄이는 기술이 아닙니다. 총 토큰과 가격은 같습니다. 사용자 경험이 중요한 화면에만 쓰고, 배치 작업에는 쓰지 않습니다.

## 핵심 개념 5: 오프라인에서 SDK 코드 검증하기

API 키 없이 SDK 코드를 테스트하려면 HTTP 클라이언트를 가짜로 바꿉니다. 현재 anthropic SDK는 `httpx2`를 쓰므로 `httpx2.MockTransport`를 주입합니다.

```python
import json
import anthropic
import httpx2

def handler(request: httpx2.Request) -> httpx2.Response:
    body = json.loads(request.content)
    return httpx2.Response(
        200,
        json={
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": body["model"],
            "content": [{"type": "text", "text": "테스트 응답"}],
            "stop_reason": "end_turn",
            "stop_sequence": None,
            "usage": {"input_tokens": 12, "output_tokens": 4},
        },
    )

client = anthropic.Anthropic(
    api_key="test",
    base_url="http://mock.local",
    http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    max_retries=0,
)
```

이렇게 하면 요청 직렬화, 응답 파싱, 오류 처리까지 실제 SDK 경로로 검증할 수 있습니다. 테스트에서 진짜 네트워크를 타지 않으므로 CI에서도 안전합니다.

> [!WARNING]
> `base_url`을 지정하지 않으면 환경 변수나 설정에 따라 실제 API로 나갈 수 있습니다. 오프라인 테스트에서는 반드시 `base_url`과 MockTransport를 함께 지정하고, `max_retries=0`으로 재시도를 끕니다. anthropic SDK 버전에 따라 HTTP 클라이언트가 `httpx`일 수도 있으므로, 설치된 SDK가 요구하는 패키지를 확인합니다.

## 실무에서는

**system 프롬프트를 한 곳에서 관리합니다.** 프롬프트가 코드 곳곳에 흩어지면 모델을 바꿀 때마다 찾아다녀야 합니다. 버전이 있는 파일이나 설정으로 두고, 변경 이력을 남깁니다.

**에러를 분류합니다.** 400은 요청을 고쳐야 하고, 429·529는 재시도, 401·403은 인증·권한 문제입니다. SDK의 재시도는 일시적 오류에만 적용되도록 하고, 최대 재시도와 백오프를 설정합니다.

**응답을 그대로 신뢰하지 않습니다.** JSON이 필요하면 구조화 출력을 쓰고, 그 전에 스키마 검증을 합니다. 텍스트에서 정규식으로 값을 뽑는 방식은 모델이 조금만 다르게 써도 깨집니다.

**토큰 예산을 둡니다.** 요청 전에 `count_tokens`로 입력을 재고, `max_tokens`로 출력을 제한합니다. 대화가 길어지면 요약·절단 규칙을 적용합니다.

**민감 정보를 보내기 전에 확인합니다.** 이미지·PDF에 주민번호나 카드 번호가 있는지, 로그에 프롬프트를 그대로 남기지 않는지 점검합니다. 데이터 보존·학습 정책은 조직의 계약과 콘솔 설정을 따릅니다.

## 과제

`exercise.py`에는 네 함수가 비어 있습니다.

1. `build_request(model, user_text, *, system=None, max_tokens=1024)`: SDK에 넘길 요청 dict를 만듭니다. 빈 텍스트, 0 이하 `max_tokens`는 `ValueError`입니다.
2. `parse_response(payload)`: 응답 dict에서 텍스트 블록을 모아 `text`, `stop_reason`, `input_tokens`, `output_tokens`, `model`을 돌려줍니다. `type`이 `message`가 아니면 `ValueError`입니다.
3. `total_input_tokens(usage)`: `input_tokens`와 캐시 생성·읽기 토큰을 합칩니다.
4. `summarize(responses)`: 여러 응답의 호출 수, 전체 입력·출력 토큰, 텍스트 목록을 집계합니다.

채점은 텍스트 블록이 여러 개인 응답, `thinking` 블록이 섞인 응답, `max_tokens`로 끝난 응답, 캐시 필드가 있는 usage를 확인합니다.

## 정리

- Messages API는 무상태입니다. 대화를 이어가려면 이전 메시지를 모두 다시 보냅니다.
- `model`, `max_tokens`, `messages`가 필수이고, `system`은 최상위 필드입니다.
- `content`는 블록 목록입니다. 텍스트·이미지·문서 블록을 조합해 멀티모달 요청을 만듭니다.
- `stop_reason`으로 완료·중단·도구 대기를 판정하고, 캐시 필드를 포함해 입력 토큰을 계산합니다.
- 스트리밍은 이벤트 순서를 따르며, 델타 종류를 구분해 누적합니다.
- 오프라인 검증은 `httpx2.MockTransport`와 `base_url`, `max_retries=0`으로 합니다.

## 다음 강의 예고

다음 강의 [도구 사용](/courses/claude/06-claude-api/02-tool-use)에서는 모델이 내 함수를 부르게 만듭니다. 도구 스키마 설계, `tool_use`와 `tool_result`의 왕복, 병렬 호출, 서버 도구와 MCP 커넥터를 다룹니다.

## 더 읽을거리

- [Messages API reference](https://platform.claude.com/docs/en/api/messages)
- [Working with messages](https://platform.claude.com/docs/en/build-with-claude/working-with-messages)
- [Vision](https://platform.claude.com/docs/en/build-with-claude/vision)
- [PDF support](https://platform.claude.com/docs/en/build-with-claude/pdf-support)
- [Streaming messages](https://platform.claude.com/docs/en/build-with-claude/streaming)
- [Token counting](https://platform.claude.com/docs/en/build-with-claude/token-counting)
