---
title: "HTTP 서버"
summary: "Hono와 Fastify로 타입 안전한 HTTP API를 만듭니다. 라우팅과 미들웨어 순서, zod·JSON Schema 요청 검증, 일관된 에러 응답, 서버를 띄우지 않는 테스트 방법까지 실무 서버의 기본기를 다룹니다."
duration: 60
level: 중급
tags: [typescript, hono, fastify, http, middleware, validation]
requiresKey: false
objectives:
  - "Hono와 Fastify의 요청 처리 흐름을 비교하고 프로젝트에 맞는 프레임워크를 선택할 수 있다"
  - "라우팅 파라미터와 상태 코드·헤더를 HTTP 의미에 맞게 설계할 수 있다"
  - "미들웨어의 실행 순서와 next()·에러 경계의 동작을 설명하고 공통 관심사를 분리할 수 있다"
  - "zod 또는 JSON Schema로 본문을 검증하고 필드 경로가 담긴 400 응답을 만들 수 있다"
  - "app.request()·inject()로 포트를 열지 않는 통합 테스트를 작성할 수 있다"
---

## 왜 필요한가요?

백엔드의 첫인상은 HTTP 응답입니다. 같은 데이터라도 `200`과 `404`를 구분하지 않거나, 검증 실패를 `500`으로 돌려주거나, 오류 메시지에 내부 스택을 노출하면 클라이언트는 올바르게 대응할 수 없습니다. 프레임워크를 고르는 일보다 **요청이 들어와 응답으로 나가는 경로를 일관되게 만드는 일**이 먼저입니다.

Node에는 `node:http`가 내장되어 있지만, 라우팅·본문 파싱·검증·에러 처리를 직접 구현하면 코드가 금방 반복됩니다. Hono와 Fastify는 이 반복을 줄이면서 TypeScript 타입을 적극적으로 활용합니다.

```ts
// node:http 로 직접 만들면 라우팅과 파싱을 모두 직접 해야 합니다.
import { createServer } from "node:http";

createServer((req, res) => {
  if (req.method === "POST" && req.url === "/orders") {
    let body = "";
    req.on("data", (chunk) => (body += chunk));
    req.on("end", () => {
      const parsed = JSON.parse(body);   // 검증·오류 처리 없음
      res.writeHead(201, { "content-type": "application/json" });
      res.end(JSON.stringify(parsed));
    });
  }
});
```

이번 강의는 Hono와 Fastify를 나란히 사용해 같은 주문 API를 만듭니다. 프레임워크 사용법을 외우는 것이 아니라, **라우팅·미들웨어·검증·에러 응답·테스트**라는 공통 구조를 익히는 것이 목표입니다. 하나를 이해하면 다른 프레임워크로 옮기는 비용은 작습니다.

## 핵심 개념 1: 요청 처리 흐름

HTTP 서버의 일은 단순합니다. 요청을 받고, 라우트를 찾고, 미들웨어를 통과시키고, 핸들러를 실행해 응답을 만듭니다.

```mermaid
flowchart LR
    A["요청"] --> B["서버·프록시<br/>본문 크기 제한"]
    B --> C["전역 미들웨어<br/>요청 ID·로그"]
    C --> D["라우트 매칭"]
    D --> E["라우트 미들웨어<br/>인증·검증"]
    E --> F["핸들러"]
    F --> G["응답"]
    E -->|"거부"| G
    F -->|"예외"| H["에러 핸들러"]
    H --> G
```

Hono는 `app.use`와 `app.get` 같은 메서드로 이 흐름을 조립합니다. Fastify는 라우트 선언과 훅(onRequest·preHandler·onSend)으로 나눕니다. 표현만 다를 뿐 순서가 중요하다는 점은 같습니다.

| 항목 | Hono | Fastify |
|---|---|---|
| 라우팅 | `app.get("/orders/:id")` | `fastify.get("/orders/:id")` |
| 검증 | `@hono/zod-validator` 등 | JSON Schema 내장 |
| 미들웨어 | `app.use(path, fn)` | `addHook`·플러그인 |
| 테스트 | `app.request()` | `app.inject()` |
| 실행 환경 | Node·Deno·Bun·엣지 | Node |
| 강점 | 얇고 이식성 높음, zod 친화 | 스키마 기반 검증·직렬화, 플러그인 생태계 |

Hono는 `Request`/`Response` 웹 표준 위에 있어 런타임 이식성이 좋습니다. Fastify는 JSON Schema로 입력과 출력을 모두 검증하고, 스키마 기반 직렬화로 응답 속도를 높입니다. 팀이 이미 쓰는 검증 방식과 배포 환경을 기준으로 고르세요.

## 핵심 개념 2: 라우팅과 HTTP 의미

라우트는 경로와 메서드의 조합입니다. 경로 파라미터는 `:id`, 와일드카드는 `*`로 표현합니다.

```ts
app.get("/orders/:id", (c) => {
  const id = c.req.param("id");   // string
  return c.json({ data: { id } });
});

app.get("/orders/:id/items/:sku", (c) => {
  const { id, sku } = c.req.param();
  return c.json({ id, sku });
});
```

경로 파라미터는 항상 문자열입니다. 숫자 ID라면 변환과 검증이 필요합니다. `Number("abc")`는 `NaN`이 되므로 검증 없이 쓰면 안 됩니다.

```ts
const id = Number(c.req.param("id"));
if (!Number.isInteger(id) || id <= 0) {
  return c.json({ error: { code: "INVALID_ID" } }, 400);
}
```

상태 코드는 클라이언트의 분기 로직을 결정합니다.

| 상황 | 코드 | 설명 |
|---|---|---|
| 조회 성공 | `200` | 본문에 데이터 |
| 생성 성공 | `201` | `Location` 헤더에 새 자원 경로 |
| 본문 없음 | `204` | 삭제·갱신 후 반환할 내용 없음 |
| 잘못된 입력 | `400` | 형식·필드 검증 실패 |
| 인증 없음 | `401` | 자격 증명 누락·만료 |
| 권한 없음 | `403` | 인증은 됐지만 금지 |
| 자원 없음 | `404` | 경로 또는 ID 없음 |
| 충돌 | `409` | 중복 생성·상태 전이 위반 |
| 검증 실패(의미) | `422` | 형식은 맞지만 규칙 위반 |
| 서버 오류 | `500` | 예상치 못한 예외 |

생성 응답에는 `Location`을 붙이는 것이 관례입니다. Hono는 `c.header("location", ...)`, Fastify는 `reply.header("location", ...)`로 설정합니다.

```ts
c.header("location", `/orders/${order.id}`);
return c.json({ data: order }, 201);
```

`POST`는 멱등(idempotent)이 아닙니다. 같은 요청을 두 번 보내면 주문이 두 개 생길 수 있습니다. 결제·주문 생성에는 클라이언트가 보낸 **멱등성 키**를 받아 중복 요청을 같은 결과로 돌려주는 설계가 필요합니다.

```ts
app.post("/orders", async (c) => {
  const key = c.req.header("idempotency-key");
  if (!key) return c.json({ error: { code: "IDEMPOTENCY_KEY_REQUIRED" } }, 400);
  const existing = await store.findByIdempotencyKey(key);
  if (existing) return c.json({ data: existing }, 200);
  // ... 생성 후 키와 결과를 함께 저장
});
```

`GET`·`PUT`·`DELETE`는 멱등이어야 합니다. 같은 요청을 반복해도 서버 상태가 같은 결과에 도달해야 재시도가 안전합니다.

## 핵심 개념 3: 미들웨어와 실행 순서

미들웨어는 핸들러 앞뒤에 공통 로직을 끼워 넣는 장치입니다. 요청 ID 부여, 로깅, 인증, CORS, 보안 헤더, 레이트 리밋이 대표적입니다.

```ts
app.use("*", async (c, next) => {
  const requestId = c.req.header("x-request-id") ?? crypto.randomUUID();
  c.set("requestId", requestId);
  c.header("x-request-id", requestId);
  const started = performance.now();
  await next();   // 다음 미들웨어·핸들러로 이동
  console.log(c.req.method, c.req.path, c.res.status, performance.now() - started);
});
```

`await next()` 앞은 요청 단계, 뒤는 응답 단계입니다. `next()`를 호출하지 않고 응답을 반환하면 이후 단계는 실행되지 않습니다. 인증 실패 시 `401`을 바로 돌려주는 패턴이 여기에 해당합니다.

```mermaid
sequenceDiagram
    participant C as 클라이언트
    participant M1 as 요청 ID
    participant M2 as 인증
    participant H as 핸들러
    participant E as 에러 핸들러
    C->>M1: GET /orders/A-1
    M1->>M2: next()
    M2->>H: 인증 통과, next()
    H-->>M2: 200 응답
    M2-->>M1: after
    M1-->>C: x-request-id 포함
    H--xE: 예외 발생 시
    E-->>M1: 500 응답
    M1-->>C: 오류 응답
```

미들웨어에서 던진 예외도 에러 핸들러로 모입니다. 이때 이미 실행 중이던 바깥 미들웨어의 `next()` 뒤 코드는 계속 실행되므로, 자원 정리와 로깅을 그곳에 둘 수 있습니다.

Fastify에서는 훅 이름이 단계를 구분합니다.

| 훅 | 시점 | 용도 |
|---|---|---|
| `onRequest` | 라우팅 전 | 요청 ID, IP 제한 |
| `preParsing` | 본문 파싱 전 | 압축 해제, 크기 제한 |
| `preValidation` | 검증 전 | 인증, 테넌트 결정 |
| `preHandler` | 핸들러 전 | 권한 검사, 로딩 |
| `onSend` | 응답 직전 | 헤더 추가, 캐시 |
| `onResponse` | 응답 후 | 로그, 메트릭 |
| `onError` | 오류 발생 | 오류 로깅·변환 |

플러그인으로 묶으면 특정 경로 그룹에만 훅을 적용할 수 있습니다. 인증이 필요한 라우트와 공개 라우트를 분리할 때 유용합니다.

## 핵심 개념 4: 요청 검증

외부 입력은 항상 의심해야 합니다. `c.req.json()`은 `any`에 가까운 값을 돌려주고, TypeScript는 그 모양을 보장하지 않습니다. 05-02에서 배운 것처럼 **경계에서 검증**해야 합니다.

Hono에서는 `@hono/zod-validator`로 zod 스키마를 붙입니다.

```ts
const CreateOrderSchema = z.object({
  customerId: z.string().min(1),
  amount: z.number().int().positive(),
});

app.post(
  "/orders",
  zValidator("json", CreateOrderSchema, (result, c) => {
    if (!result.success) {
      return c.json(
        {
          error: {
            code: "VALIDATION_ERROR",
            issues: result.error.issues.map((issue) => ({
              path: issue.path.join("."),
              message: issue.message,
            })),
          },
        },
        400,
      );
    }
  }),
  (c) => {
    const body = c.req.valid("json");   // 검증된 타입
    return c.json({ data: body }, 201);
  },
);
```

`c.req.valid("json")`의 타입은 스키마에서 추론됩니다. 검증과 타입이 한 곳에서 관리되므로 필드를 추가할 때 둘이 어긋나지 않습니다.

Fastify는 JSON Schema를 내장 지원합니다.

```ts
fastify.post<{ Body: { customerId: string; amount: number } }>(
  "/orders",
  {
    schema: {
      body: {
        type: "object",
        required: ["customerId", "amount"],
        additionalProperties: false,
        properties: {
          customerId: { type: "string", minLength: 1 },
          amount: { type: "integer", minimum: 1 },
        },
      },
    },
  },
  async (request) => ({ data: request.body }),
);
```

Fastify의 스키마는 런타임 검증과 응답 직렬화에 모두 쓰입니다. `additionalProperties: false`를 두면 예상하지 못한 필드를 거부합니다. Hono의 zod 객체도 기본적으로 알 수 없는 키를 제거하므로, 둘 다 **허용 목록** 방식으로 동작합니다.

검증에서 자주 하는 실수는 다음과 같습니다.

- **문자열 숫자를 거부한다.** 폼·쿼리스트링은 모두 문자열입니다. 본문이 JSON이라면 숫자로 보내도록 계약을 정하고, 아니라면 `z.coerce.number()`를 씁니다.
- **필드 경로를 잃는다.** `issue.path`를 버리고 "잘못된 입력"만 돌려주면 클라이언트가 어느 필드를 표시해야 할지 모릅니다.
- **검증 후 다시 캐스팅한다.** `as CreateOrder`로 단언하면 검증의 의미가 사라집니다. 검증된 값을 그대로 쓰세요.
- **본문 크기를 제한하지 않는다.** 거대한 JSON은 파싱·검증 자체로 메모리를 소모합니다. 프레임워크의 body limit을 함께 설정합니다.

## 핵심 개념 5: 에러 처리와 응답 형식

오류 응답은 클라이언트가 기계적으로 처리할 수 있어야 합니다. 코드·메시지·필드 경로·요청 ID를 일관된 모양으로 돌려줍니다.

```ts
app.onError((error, c) => {
  console.error("unhandled", { requestId: c.get("requestId"), error });
  return c.json(
    {
      error: {
        code: "INTERNAL",
        message: "잠시 후 다시 시도해 주세요",
        requestId: c.get("requestId"),
      },
    },
    500,
  );
});
```

내부 예외 메시지와 스택을 그대로 노출하지 않습니다. DB 오류 메시지에는 테이블·컬럼 이름이 들어 있고, 스택에는 파일 경로가 들어 있습니다. 사용자에게는 일반 메시지를, 로그에는 상세 정보를 남깁니다.

도메인 오류는 별도의 클래스로 구분하면 상태 코드 매핑이 깔끔해집니다.

```ts
class HttpError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message);
  }
}

app.onError((error, c) => {
  if (error instanceof HttpError) {
    return c.json({ error: { code: error.code, message: error.message } }, error.status);
  }
  return c.json({ error: { code: "INTERNAL" } }, 500);
});
```

`404`는 두 종류를 구분하세요. **경로가 없는 경우**와 **자원이 없는 경우**입니다. 둘 다 `404`지만, 메시지와 로그 레벨을 다르게 두면 운영에서 도움이 됩니다. Hono의 `notFound`, Fastify의 `setNotFoundHandler`가 경로 없음를 담당합니다.

CORS·보안 헤더·레이트 리밋도 미들웨어로 처리합니다. CORS는 허용 오리진을 명시하고, 자격 증명을 허용할 때 `*`를 쓰지 않습니다. 보안 헤더는 `x-content-type-options: nosniff`, `frame-ancestors`, `content-security-policy` 등을 최소한으로 설정합니다.

## 핵심 개념 6: 서버를 띄우지 않는 테스트

HTTP 테스트는 실제 포트를 열 필요가 없습니다. Hono의 `app.request()`는 `Request`를 받아 `Response`를 돌려주고, Fastify의 `inject()`는 내부 라이트 인젝션으로 요청을 처리합니다.

```ts
const res = await app.request("/orders", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ customerId: "C-01", amount: 1000 }),
});
assert.equal(res.status, 201);
const body = (await res.json()) as { data: { id: string } };
assert.match(body.data.id, /^A-/);
```

```ts
const res = await fastify.inject({
  method: "POST",
  url: "/orders",
  payload: { customerId: "C-01", amount: 1000 },
});
assert.equal(res.statusCode, 201);
```

이 방식의 장점은 다음과 같습니다.

- 포트 충돌·방화벽·CI 환경 문제가 없습니다.
- 테스트가 밀리초 단위로 끝나 병렬 실행이 쉽습니다.
- 서버 설정(타임아웃, TLS)을 제외한 애플리케이션 로직을 검증할 수 있습니다.

단, 실제 네트워크 스택·프록시·TLS·타임아웃은 검증되지 않습니다. 배포 전에는 최소 한 번 실제 포트로 스모크 테스트를 하세요.

테스트는 성공 경로만 확인하면 부족합니다. 다음 표를 기본 세트로 삼으세요.

| 범주 | 예 |
|---|---|
| 성공 | 생성 201, 조회 200 |
| 검증 | 필드 누락·음수·문자열 숫자 → 400 |
| 없음 | 없는 ID → 404, 없는 경로 → 404 |
| 인증 | 토큰 없음 → 401, 권한 없음 → 403 |
| 충돌 | 중복 키 → 409 |
| 서버 오류 | 저장소 예외 → 500, 내부 메시지 비노출 |
| 헤더 | 요청 ID 전파, `location`, 보안 헤더 |

## 실무에서는

**프레임워크보다 계약이 먼저.** 응답 형식(`{ data }` vs `{ error }`), 오류 코드 이름, 페이지네이션 파라미터를 먼저 정하고 코드에 반영하세요. 엔드포인트마다 모양이 다르면 클라이언트에 어댑터가 쌓입니다.

**요청 ID는 끝까지 전파.** 게이트웨이가 만든 ID를 받아 로그·에러 응답·다운스트림 호출 헤더에 넣습니다. 장애 시 한 요청의 흐름을 추적할 수 있습니다.

**타임아웃과 취소.** 핸들러에서 외부 호출에 `AbortSignal.timeout(3000)`을 넘기고, 클라이언트가 끊으면 `request.signal`로 전파합니다. 취소된 요청의 DB 쓰기를 막아야 합니다.

**본문 크기·동시성 제한.** 파일 업로드와 JSON 본문에 상한을 두고, 무거운 엔드포인트는 동시 실행 수를 제한합니다.

**헬스체크 분리.** `GET /health`는 프로세스 생존만, `GET /ready`는 DB·캐시 연결까지 확인합니다. 오케스트레이터는 둘을 다르게 사용합니다.

**프록시 헤더 신뢰 범위.** `x-forwarded-for`·`x-forwarded-proto`는 신뢰할 수 있는 프록시에서만 받습니다. 아무나 보낸 값을 믿으면 IP 기반 제한이 우회됩니다.

**JSON Schema와 zod의 역할 분담.** Fastify는 스키마 기반 직렬화·검증이 강하고, Hono는 zod로 타입 추론을 얻기 쉽습니다. 한 프로젝트에서 둘을 섞기보다 한 가지 검증 방식을 일관되게 쓰세요.

▶ 오른쪽 IDE의 `examples/01_hono.ts` 를 실행해 보세요. 요청 ID 미들웨어, zod 검증, 201·400·404 응답을 `app.request()`로 확인합니다. 이어서 `examples/02_fastify.ts` 에서 JSON Schema 검증과 `inject()`를, `examples/03_middleware_order.ts` 에서 미들웨어 실행 순서와 예외 전파를 확인하세요.

## 정리

- HTTP 서버의 핵심은 라우팅 → 미들웨어 → 핸들러 → 에러 처리의 일관된 흐름입니다.
- Hono는 웹 표준·zod 친화, Fastify는 스키마 기반 검증·직렬화가 강점입니다.
- 경로 파라미터는 문자열이므로 변환·검증하고, 상태 코드와 `Location` 헤더를 의미에 맞게 씁니다.
- 미들웨어는 `next()` 앞뒤로 요청·응답 단계를 나누며, 인증 실패 시 이후 단계를 막습니다.
- 검증은 경계에서 zod 또는 JSON Schema로 수행하고, 필드 경로가 담긴 400을 반환합니다.
- 내부 예외 메시지·스택은 노출하지 않고 요청 ID로 로그와 응답을 연결합니다.
- `app.request()`·`inject()`로 포트 없이 빠르게 통합 테스트를 작성합니다.

실습 과제(`exercise.ts`)에서는 주문 API를 직접 완성합니다. 요청 ID 미들웨어, 조회·목록·생성 라우트, zod 검증, 저장소 예외의 500 변환, 404 처리를 구현하고 `app.request()` 기반 채점을 통과해야 합니다.

## 다음 강의 예고

API가 메모리 `Map`에만 데이터를 두면 재시작할 때 모두 사라집니다. [데이터베이스](/courses/typescript/06-node-backend/03-database)에서는 `node:sqlite`로 실제 SQL을 실행하고, Drizzle로 타입 안전한 쿼리를 작성하며, 마이그레이션으로 스키마를 관리합니다. 트랜잭션과 인덱스도 함께 다룹니다.

## 더 읽을거리

- [Hono 문서](https://hono.dev/)
- [Fastify 문서](https://fastify.dev/)
- [MDN — HTTP 응답 상태 코드](https://developer.mozilla.org/ko/docs/Web/HTTP/Status)
- [MDN — HTTP 헤더](https://developer.mozilla.org/ko/docs/Web/HTTP/Headers)
- [OWASP — REST Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)
