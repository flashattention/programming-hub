---
title: "캡스톤 1: 끝에서 끝까지 타입 안전한 API"
summary: "zod 스키마를 단일 진실로 삼아 Hono 서버와 타입 추론 클라이언트를 연결합니다. 경계 검증, 오류 봉투, 상태 코드, app.request 기반 계약 테스트까지 한 흐름으로 구현합니다."
duration: 65
level: 고급
tags: [typescript, zod, hono, api, type-safety, capstone]
requiresKey: false
objectives:
  - "zod 스키마에서 요청·응답 타입을 추론해 서버와 클라이언트가 같은 계약을 쓰게 할 수 있다"
  - "Hono 라우트에서 입력을 검증하고 일관된 오류 봉투와 상태 코드로 응답할 수 있다"
  - "서버의 AppType 을 hc 클라이언트에 전달해 네트워크 없이 타입 추론을 확인할 수 있다"
  - "app.request 로 성공·검증 실패·충돌·없음 시나리오를 테이블 형태로 테스트할 수 있다"
  - "경계 검증과 도메인 규칙을 분리해 API 계약이 런타임과 타입 모두에서 유지되게 할 수 있다"
---

## 왜 필요한가요?

프론트엔드와 백엔드가 같은 저장소에 있어도 계약은 쉽게 어긋납니다. 서버는 `amount` 를 숫자로 받는다고 생각하는데 클라이언트는 문자열로 보내고, 서버가 오류를 `{ message }` 로 돌려주는데 클라이언트는 `{ error }` 를 읽습니다. 타입이 있어도 경계에서 `as` 로 단언하면 컴파일러는 아무 말도 하지 않습니다.

현업에서 "타입 안전한 API"는 다음 세 가지가 함께 맞을 때 성립합니다.

1. **스키마**: 요청과 응답의 실제 모양을 런타임에서 검증합니다.
2. **타입**: 스키마에서 타입을 추론해 서버와 클라이언트가 같은 정의를 씁니다.
3. **테스트**: 경계의 실패 경로(400·404·409)를 실제 요청으로 확인합니다.

이번 캡스톤에서는 주문 API를 만들며 세 가지를 연결합니다. 코드 생성 도구 없이, zod와 Hono의 타입 추론만으로 끝에서 끝까지 계약을 유지하는 방법을 봅니다.

## 핵심 개념 1: 계약을 스키마로 정의하기

스키마를 먼저 정의하면 타입은 따라옵니다.

```ts
import { z } from "zod";

export const OrderStatus = z.enum(["pending", "paid", "cancelled"]);

export const OrderSchema = z.object({
  id: z.string().min(1),
  customerId: z.string().min(1),
  amount: z.number().int().positive(),
  status: OrderStatus,
  createdAt: z.string().min(1),
});

export const CreateOrderSchema = OrderSchema
  .pick({ customerId: true, amount: true })
  .strict();

export type Order = z.infer<typeof OrderSchema>;
export type CreateOrderInput = z.infer<typeof CreateOrderSchema>;
```

`z.infer` 는 스키마에서 타입을 추출합니다. 타입을 따로 선언하면 스키마와 어긋날 수 있으므로, **한쪽만 진실**로 두는 것이 좋습니다. 보통 스키마를 진실로 두고 타입을 추론합니다.

`strict()` 는 알 수 없는 키를 거부합니다. 기본 zod 객체는 모르는 키를 조용히 제거합니다. 제거가 의도된 동작이라면 괜찮지만, 클라이언트가 `status` 를 함께 보냈는데 서버가 무시하면 "왜 내가 보낸 값이 반영되지 않지?"라는 혼란이 생깁니다. 생성 입력에서는 `strict()` 로 명시적으로 거부하는 편이 안전합니다.

```ts
const result = CreateOrderSchema.safeParse({ customerId: "c1", amount: -1 });
if (!result.success) {
  console.log(result.error.issues);
  // [{ path: ["amount"], message: "Too small: expected number to be >0" }]
}
```

`safeParse` 는 예외를 던지지 않고 결과를 돌려줍니다. API 경계에서는 `parse` 보다 `safeParse` 가 다루기 쉽습니다. 오류를 400 응답으로 변환해야 하기 때문입니다.

> [!IMPORTANT]
> 스키마는 **경계**에 둡니다. HTTP 요청 본문, 쿼리, 환경 변수, 외부 API 응답이 경계입니다. 도메인 내부까지 모든 함수에 스키마를 붙이면 검증이 중복되고 느려집니다. 경계에서 한 번 검증하고, 내부에서는 검증된 타입을 신뢰합니다.

## 핵심 개념 2: Hono 라우트와 검증

Hono는 `zValidator` 미들웨어로 요청 부분을 검증합니다. 검증에 성공하면 `c.req.valid("json")` 이 타입화된 값을 돌려줍니다.

```ts
import { Hono } from "hono";
import { zValidator } from "@hono/zod-validator";

export function createOrderApp(store = new OrderStore()) {
  return new Hono()
    .post(
      "/orders",
      zValidator("json", CreateOrderSchema, (result, c) => {
        if (!result.success) {
          const details = result.error.issues.map(
            (issue) => `${issue.path.join(".")}: ${issue.message}`,
          );
          return c.json(errorBody("VALIDATION_ERROR", "입력이 올바르지 않습니다", details), 400);
        }
      }),
      (c) => {
        const order = store.create(c.req.valid("json"));
        return c.json(order, 201);
      },
    )
    .get("/orders/:id", (c) => {
      const order = store.get(c.req.param("id"));
      if (!order) return c.json(errorBody("NOT_FOUND", "주문을 찾을 수 없습니다"), 404);
      return c.json(order);
    });
}
```

`zValidator` 의 세 번째 인자는 실패 시 응답을 커스터마이즈하는 훅입니다. 이것이 없으면 Hono가 기본 400 응답을 만듭니다. 기본 응답도 나쁘지 않지만, 클라이언트가 오류를 일관되게 처리하려면 **오류 봉투**를 통일하는 편이 좋습니다.

검증 대상은 본문만이 아닙니다. `zValidator("query", ...)` 로 쿼리 문자열을, `zValidator("param", ...)` 으로 경로 매개변수를 검증할 수 있습니다. 쿼리는 항상 문자열로 들어오므로 `z.coerce.number()` 같은 변환이 필요할 때가 많습니다. 경로 매개변수는 `z.string().uuid()` 처럼 형식을 고정해 잘못된 ID가 도메인까지 들어오지 않게 합니다. 본문이 JSON인데 `Content-Type` 이 다르면 파싱 단계에서 실패할 수 있으므로, 클라이언트와 서버가 같은 헤더를 쓰는지도 계약 테스트에서 확인하세요.

```ts
export type ErrorBody = {
  error: { code: string; message: string; details?: string[] };
};

export function errorBody(code: string, message: string, details?: string[]): ErrorBody {
  return { error: { code, message, ...(details ? { details } : {}) } };
}
```

성공 응답과 오류 응답의 모양을 분리하면 클라이언트가 `if ("error" in body)` 로 좁힐 수 있습니다. `code` 는 문자열 열거형으로 두어 클라이언트가 분기하기 쉽게 합니다.

```ts
type ApiErrorCode = "VALIDATION_ERROR" | "NOT_FOUND" | "CONFLICT" | "INTERNAL";
```

라우트 핸들러는 **도메인 규칙**을 담당합니다. "pending 상태에서만 결제할 수 있다"는 검증 스키마가 아니라 도메인 규칙입니다. 이런 규칙은 저장소나 도메인 함수에 두고, 라우트는 결과를 HTTP 상태로 매핑합니다.

```ts
const result = store.pay(id);
if (result === "not_found") return c.json(errorBody("NOT_FOUND", "주문을 찾을 수 없습니다"), 404);
if (result === "invalid_state") return c.json(errorBody("CONFLICT", "pending 상태에서만 결제할 수 있습니다"), 409);
return c.json(result);
```

## 핵심 개념 3: 타입 추론 클라이언트

Hono는 서버의 라우트 타입에서 클라이언트 타입을 추론합니다.

```ts
import { hc } from "hono/client";

export type AppType = ReturnType<typeof createOrderApp>;

const app = createOrderApp();
const client = hc<AppType>("http://localhost", { fetch: app.request });

const response = await client.orders.$post({
  json: { customerId: "cust_1", amount: 12000 },
});
```

`json` 인자는 `CreateOrderSchema` 에서 추론됩니다. `amount` 를 빼먹거나 문자열로 보내면 컴파일 오류가 납니다. 응답의 상태 코드와 본문 타입도 라우트 정의에서 추론됩니다.

```ts
const fetched = await client.orders[":id"].$get({ param: { id: "ord_1" } });
if (fetched.status === 200) {
  const order = await fetched.json();
  // order 는 Order 로 추론됩니다.
}
```

실제 배포에서는 `baseUrl` 만 실제 서버로 바꿉니다. 테스트에서는 `fetch: app.request` 를 주입해 네트워크 없이 같은 코드를 실행합니다. 이 패턴은 "서버를 띄우지 않고도 클라이언트 계약을 검증"할 수 있게 합니다.

```mermaid
flowchart LR
    A["zod 스키마"] --> B["서버 타입 AppType"]
    B --> C["hc 클라이언트"]
    C --> D["요청 입력 타입"]
    C --> E["응답 타입"]
    A --> F["런타임 검증"]
    F --> G["400 오류 봉투"]
```

> [!TIP]
> 클라이언트 타입은 **서버 코드를 import** 해서 얻습니다. 별도 코드 생성 단계가 없어 편리하지만, 서버와 클라이언트가 같은 TypeScript 프로젝트에 있어야 합니다. 물리적으로 분리된 팀이라면 OpenAPI나 tRPC 같은 계약 공유 방식을 검토하세요.

## 핵심 개념 4: 오류 봉투와 상태 코드

HTTP 상태 코드는 결과의 종류를 나타냅니다. 같은 "실패"라도 원인이 다르면 코드가 달라져야 합니다.

| 상황 | 상태 | code | 클라이언트 행동 |
|---|---|---|---|
| JSON 형식 오류 | 400 | `VALIDATION_ERROR` | 입력 수정 |
| 인증 없음 | 401 | `UNAUTHORIZED` | 로그인 |
| 권한 없음 | 403 | `FORBIDDEN` | 권한 요청 |
| 리소스 없음 | 404 | `NOT_FOUND` | 목록으로 이동 |
| 상태 충돌 | 409 | `CONFLICT` | 새로고침 후 재시도 |
| 서버 오류 | 500 | `INTERNAL` | 재시도·문의 |

```mermaid
flowchart TD
    A["요청"] --> B{"스키마 통과?"}
    B -->|아니요| C["400 VALIDATION_ERROR"]
    B -->|예| D{"리소스 존재?"}
    D -->|아니요| E["404 NOT_FOUND"]
    D -->|예| F{"도메인 규칙 통과?"}
    F -->|아니요| G["409 CONFLICT"]
    F -->|예| H["200/201 성공"]
```

오류 응답에 내부 예외 메시지나 스택을 그대로 넣지 마세요. 운영에서는 `INTERNAL` 코드와 요청 ID만 돌려주고, 상세 로그는 서버에 남깁니다. 검증 오류의 `details` 는 사용자 입력을 고치는 데 필요하므로 포함해도 됩니다.

목록 API는 처음부터 페이지네이션을 설계합니다. `{ items }` 만 돌려주면 데이터가 늘어날 때 응답이 무한히 커집니다. 커서 기반 페이지네이션은 `{ items, nextCursor }` 형태로 다음 페이지를 표현하고, 클라이언트는 `nextCursor` 가 없을 때 끝으로 판단합니다. 오프셋 방식은 구현이 쉽지만 중간에 데이터가 추가되면 중복·누락이 생길 수 있습니다. 정렬 기준과 커서의 불변성을 함께 문서화하세요.

```ts
// 좋지 않은 예: 내부 구현 노출
return c.json({ error: { message: error.stack } }, 500);

// 좋은 예: 안전한 메시지 + 요청 ID
return c.json({ error: { code: "INTERNAL", message: "잠시 후 다시 시도하세요", requestId } }, 500);
```

## 핵심 개념 5: 계약 테스트

타입이 맞아도 런타임 동작은 틀릴 수 있습니다. 계약 테스트는 실제 요청으로 성공과 실패 경로를 확인합니다.

```ts
const app = createOrderApp();

const created = await app.request("/orders", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ customerId: "cust_1", amount: 12000 }),
});
assert.equal(created.status, 201);
```

`app.request` 는 서버를 띄우지 않고 Hono 앱에 직접 요청합니다. 빠르고 결정적이며, 포트 충돌이나 타이밍 문제가 없습니다.

테스트는 다음 계층으로 나눕니다.

| 계층 | 확인 | 예 |
|---|---|---|
| 스키마 단위 | 입력 검증 규칙 | 음수 금액 거부 |
| 라우트 단위 | 상태 코드·오류 봉투 | 404, 409 |
| 클라이언트 통합 | 타입 추론·요청 형식 | hc 로 생성→조회 |
| 도메인 단위 | 상태 전이 | pending→paid, 중복 결제 |

```ts
const invalid = await app.request("/orders", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ customerId: "", amount: -1 }),
});
assert.equal(invalid.status, 400);

const duplicate = await app.request(`/orders/${id}/pay`, { method: "POST" });
assert.equal(duplicate.status, 409);
```

▶ `examples/01_schema_contract.ts` 에서 스키마와 도메인 전이를, `examples/02_hono_api.ts` 에서 서버와 오류 봉투를, `examples/03_typed_client.ts` 에서 hc 클라이언트와 계약 테스트를 실행해 보세요.

## 실무에서는

**스키마를 패키지로 공유하세요.** 서버와 클라이언트가 다른 저장소에 있다면 스키마 패키지를 만들어 양쪽이 의존하게 합니다. 스키마 버전과 API 버전을 함께 관리하면 계약 변경을 추적하기 쉽습니다.

**응답 스키마도 검증하세요.** 요청만 검증하고 응답은 타입 단언으로 넘기기 쉽습니다. 서버가 실수로 필드를 빠뜨리면 클라이언트에서 런타임 오류가 납니다. 개발·테스트 환경에서는 응답도 `OrderSchema.parse` 로 확인하는 편이 좋습니다. 성능이 중요한 운영에서는 샘플링하거나 테스트에서만 검증합니다.

**오류 코드를 열거형으로 고정하세요.** `code: string` 은 오타를 컴파일러가 잡지 못합니다. `as const` 객체나 zod enum으로 정의하고, 클라이언트의 분기와 문서가 같은 목록을 쓰게 합니다.

**상태 코드를 도메인과 매핑하세요.** "이미 결제됨"을 400으로 돌려주는 API가 많지만, 클라이언트가 재시도 여부를 판단하려면 409가 더 명확합니다. 팀의 API 가이드에 매핑 표를 두세요.

**계약 테스트에 실패 경로를 넣으세요.** 성공 경로만 테스트하면 오류 봉투가 깨져도 모릅니다. 최소한 400·404·409를 각각 하나씩 확인합니다.

**타입 테스트를 함께 두세요.** `@ts-expect-error` 로 잘못된 요청이 컴파일되지 않는지 확인합니다. 런타임 테스트만으로는 클라이언트 타입이 느슨해진 것을 발견하기 어렵습니다.

## 정리

- zod 스키마를 단일 진실로 두고 `z.infer` 로 요청·응답 타입을 만듭니다.
- 경계에서 `safeParse`/`zValidator` 로 검증하고, 내부 도메인은 검증된 타입을 신뢰합니다.
- Hono 라우트는 도메인 결과를 상태 코드와 오류 봉투로 매핑합니다.
- `AppType` 을 `hc` 에 전달하면 서버 타입이 클라이언트 입력·응답 타입으로 추론됩니다.
- `app.request` 로 네트워크 없이 성공·검증 실패·충돌·없음 경로를 테스트합니다.
- 응답 스키마와 오류 코드도 계약의 일부로 관리합니다.

실습(`exercise.ts`)에서는 재고 API의 생성·조회·필터 라우트와 hc 클라이언트를 완성합니다. 채점은 201·400·404·409 상태, 중복 SKU, 카테고리 필터, 클라이언트 타입 오류를 확인합니다.

## 다음 강의 예고

API 계약을 코드로 고정했다면, 다음 강의 [캡스톤 2: TypeScript로 MCP 서버 만들기](/courses/typescript/09-capstone-trends/02-capstone-mcp-tool)에서는 AI 에이전트가 호출하는 도구를 설계합니다. 입력 스키마, 구조화된 출력, 오류 처리, 권한 있는 작업의 확인 절차를 MCP SDK로 구현합니다.

## 더 읽을거리

- [zod — Documentation](https://zod.dev/)
- [Hono — Validation](https://hono.dev/docs/guides/validation)
- [Hono — RPC / Client](https://hono.dev/docs/guides/rpc)
- [MDN — HTTP response status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status)
- [OpenAPI Specification](https://spec.openapis.org/oas/latest.html)
