---
title: "런타임 검증"
summary: "타입이 지워진 뒤에도 안전하려면 경계에서 실제 데이터를 검증해야 합니다. zod 스키마로 API 응답·환경 변수·웹훅을 검증하고, 스키마에서 타입을 추론해 타입과 검증을 하나의 진실로 유지하는 방법을 배웁니다."
duration: 60
level: 중급
tags: [typescript, zod, runtime-validation, schema, environment]
requiresKey: false
objectives:
  - "타입이 런타임 데이터를 검증하지 못하는 이유를 설명하고, 검증이 필요한 경계를 식별할 수 있다"
  - "zod 스키마를 작성하고 parse·safeParse 의 차이와 오류 이슈 구조를 활용할 수 있다"
  - "z.infer 로 스키마에서 타입을 추론해 타입과 검증 규칙을 한 곳에서 관리할 수 있다"
  - "환경 변수와 판별 유니온 웹훅을 검증하고, 실패 시 애플리케이션을 안전하게 중단할 수 있다"
  - "검증 비용·민감 정보·스키마 버전 불일치를 고려해 검증 위치와 범위를 판단할 수 있다"
---

## 왜 필요한가요?

TypeScript 의 타입은 컴파일이 끝나면 사라집니다. 그래서 다음 코드는 컴파일을 통과하지만 실행 중에 터집니다.

```ts
type Order = { id: string; amount: number };

const response = await fetch("/api/orders/A-1001");
const order = (await response.json()) as Order;   // 검증 없이 단언
order.amount.toFixed();                            // amount 가 없으면 TypeError
```

`as Order` 는 "서버가 이 모양일 것이다"라는 **주장**입니다. 서버가 필드를 바꾸거나, 프록시가 오류 HTML 을 돌려주거나, `amount` 를 문자열로 직렬화해도 TypeScript 는 알지 못합니다. 타입은 코드가 기대하는 모양을 표현할 뿐, 실제 데이터를 검사하지 않습니다.

런타임 검증(runtime validation)은 이 간극을 메웁니다. 외부에서 들어오는 값(HTTP 요청·응답, 환경 변수, 로컬 스토리지, 메시지 큐, 웹훅, 서드파티 SDK)을 **경계(boundary)** 에서 검사하고, 통과한 값만 내부로 들입니다. 이번 강의에서는 zod 를 사용해 스키마를 작성하고, 스키마에서 타입을 추론해 타입과 검증을 하나의 진실로 유지하는 방법을 배웁니다.

## 핵심 개념 1: 타입이 닿지 않는 곳

타입 검사는 컴파일 시점에 끝납니다. 런타임에 값이 만들어지는 지점은 모두 경계입니다.

| 경계 | 예 | 위험 |
|---|---|---|
| HTTP 응답 | `fetch().json()` | 필드 누락·타입 변경·오류 페이지 |
| HTTP 요청 본문 | 폼·JSON API | 악의적 입력·과대 payload |
| 환경 변수 | `process.env.PORT` | 항상 문자열·누락·오타 |
| 로컬 스토리지 | `JSON.parse(localStorage)` | 이전 버전 데이터·변조 |
| 메시지 큐 | 웹훅·이벤트 | 스키마 버전 불일치 |
| 서드파티 SDK | 결제·메일 | 문서와 실제 응답 불일치 |

내부 코드는 검증된 타입을 신뢰할 수 있지만, 경계에서는 신뢰할 수 없습니다. 그래서 검증은 **가능한 한 바깥에서, 한 번만** 수행합니다.

```mermaid
flowchart LR
    A["외부 데이터 unknown"] --> B{"경계 검증"}
    B -->|"실패"| C["오류 응답·로그·중단"]
    B -->|"성공"| D["검증된 도메인 타입"]
    D --> E["내부 로직은 타입 신뢰"]
```

`unknown` 으로 받는 습관이 중요합니다. `any` 로 받으면 검증 전에도 모든 프로퍼티에 접근할 수 있어, 실수로 검증을 건너뛰게 됩니다.

```ts
async function loadOrder(id: string): Promise<unknown> {
  const response = await fetch(`/api/orders/${id}`);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();   // 아직 unknown
}
```

## 핵심 개념 2: zod 스키마와 parse

zod 는 스키마를 값으로 정의하고, 그 스키마로 데이터를 검증합니다. 스키마는 런타임 객체이므로 실제 검사가 가능합니다.

```ts
import { z } from "zod";

const OrderSchema = z.object({
  id: z.string().startsWith("A-"),
  customerId: z.string().min(1),
  amount: z.number().nonnegative(),
  status: z.enum(["paid", "shipped", "cancelled"]),
  items: z.array(
    z.object({
      sku: z.string().min(1),
      quantity: z.number().int().positive(),
    }),
  ).min(1),
  note: z.string().optional(),
});

type Order = z.infer<typeof OrderSchema>;
```

`z.infer` 는 스키마에서 TypeScript 타입을 추출합니다. 이제 `Order` 는 스키마와 자동으로 일치하며, 필드를 추가하면 타입도 따라옵니다. 타입을 따로 선언하지 않으므로 **두 개의 진실**이 생기지 않습니다.

### parse vs safeParse

```ts
const order = OrderSchema.parse(raw);          // 실패하면 ZodError throw
const result = OrderSchema.safeParse(raw);     // 성공/실패를 값으로 반환

if (result.success) {
  console.log(result.data.amount);
} else {
  for (const issue of result.error.issues) {
    console.log(issue.path.join("."), issue.message);
  }
}
```

`parse` 는 실패 시 예외를 던집니다. 애플리케이션 시작 시 환경 변수처럼 "실패하면 진행할 수 없는" 곳에 적합합니다. `safeParse` 는 사용자 입력처럼 실패를 정상 흐름으로 처리해야 하는 곳에 적합합니다. HTTP 핸들러에서 예외를 던지면 500 이 되기 쉬우므로, 입력 검증에는 `safeParse` 로 400 응답을 만드는 편이 좋습니다.

`issue.path` 는 중첩 필드의 경로 배열입니다. `issue.message` 는 사람이 읽을 수 있는 설명입니다. 폼 오류로 매핑할 때 이 두 값을 사용합니다.

```ts
const errors: Record<string, string> = {};
if (!result.success) {
  for (const issue of result.error.issues) {
    errors[issue.path.join(".")] = issue.message;
  }
}
```

### 변환과 기본값

zod 는 검증뿐 아니라 변환도 합니다. 환경 변수처럼 모든 값이 문자열인 곳에서 유용합니다.

```ts
const PortSchema = z.coerce.number().int().min(1).max(65535);
const Port = PortSchema.parse("8080");   // 8080 (number)

const FlagSchema = z.enum(["true", "false"]).transform((value) => value === "true");
const enabled = FlagSchema.parse("true");   // true (boolean)
```

`default` 는 입력이 `undefined` 일 때 값을 채웁니다. `optional` 은 `undefined` 를 허용하지만 기본값을 넣지는 않습니다. 둘의 차이를 구분하세요.

```ts
const WithDefault = z.string().default("guest");
const Optional = z.string().optional();
```

`refine` 으로 두 필드의 관계를 검사할 수 있습니다.

```ts
const DateRangeSchema = z.object({
  from: z.coerce.date(),
  to: z.coerce.date(),
}).refine((range) => range.from <= range.to, {
  message: "시작일은 종료일보다 늦을 수 없습니다",
  path: ["to"],
});
```

`refine` 은 객체 전체를 받으므로 필드 간 규칙에 적합합니다. 단일 필드 규칙은 `min`·`max`·`regex` 같은 내장 검증을 우선 사용하세요.

## 핵심 개념 3: 스키마 재사용과 판별 유니온

스키마도 타입처럼 조합할 수 있습니다.

```ts
const OrderSummarySchema = OrderSchema.pick({ id: true, amount: true, status: true });
const PublicOrderSchema = OrderSchema.omit({ note: true });
const UpdateOrderSchema = OrderSchema.pick({ amount: true, status: true }).partial();

type OrderSummary = z.infer<typeof OrderSummarySchema>;
```

`pick`·`omit`·`partial`·`extend` 로 파생 스키마를 만들면 검증 규칙이 중복되지 않습니다. 다만 `omit` 한 필드가 정말 응답에 없어야 하는지, 서버가 여전히 보내는 것은 아닌지 확인하세요. zod 의 기본 객체 스키마는 **알 수 없는 키를 제거**합니다. 원본 키를 보존하는 옵션도 있지만, 보안상 허용할 키를 명시하고 나머지는 거부하는 편이 낫습니다.

### 판별 유니온

이벤트·웹훅처럼 여러 모양이 섞인 데이터는 `discriminatedUnion` 으로 검증합니다.

```ts
const WebhookSchema = z.discriminatedUnion("type", [
  z.object({
    type: z.literal("order.created"),
    data: z.object({ orderId: z.string(), amount: z.number() }),
  }),
  z.object({
    type: z.literal("order.shipped"),
    data: z.object({ orderId: z.string(), trackingNumber: z.string() }),
  }),
]);

type Webhook = z.infer<typeof WebhookSchema>;
```

판별 필드(`type`)로 먼저 분기하므로 오류 메시지가 명확하고, TypeScript 의 내로잉도 정확히 동작합니다. `switch` 의 `default` 에서 `never` 검사를 두면 새 이벤트 추가 시 처리를 강제할 수 있습니다.

```ts
function handle(event: Webhook): string {
  switch (event.type) {
    case "order.created": return event.data.orderId;
    case "order.shipped": return event.data.trackingNumber;
    default: {
      const exhaustive: never = event;
      return exhaustive;
    }
  }
}
```

## 핵심 개념 4: 환경 변수 검증

`process.env` 의 값은 항상 `string | undefined` 입니다. 숫자·불리언·URL 도 문자열로 들어오고, 오타나 누락은 런타임까지 발견되지 않습니다.

```ts
const EnvSchema = z.object({
  NODE_ENV: z.enum(["development", "test", "production"]).default("development"),
  PORT: z.coerce.number().int().min(1).max(65535).default(3000),
  DATABASE_URL: z.url(),
  COUPONS: z.enum(["true", "false"]).default("false").transform((v) => v === "true"),
});

type Env = z.infer<typeof EnvSchema>;

export const env = EnvSchema.parse(process.env);
```

애플리케이션 시작 시 한 번 `parse` 하고, 이후에는 `env.PORT` 를 숫자로 씁니다. 실패하면 프로세스를 종료해, 잘못된 설정으로 트래픽을 받는 상황을 막습니다.

```ts
try {
  const env = EnvSchema.parse(process.env);
  startServer(env);
} catch (error) {
  console.error("환경 변수 검증 실패", error);
  process.exit(1);
}
```

주의할 점이 있습니다.

- **비밀 값 로깅 금지.** 검증 오류 메시지에 값이 포함될 수 있으므로, `DATABASE_URL`·API 키는 로그에 그대로 남기지 않습니다.
- **기본값의 위험.** 프로덕션에서 `PORT` 기본값이 적용되면 의도와 다른 포트로 뜰 수 있습니다. 환경별로 필수/선택을 다르게 정의하세요.
- **`process.env` 전체를 넣지 않기.** 테스트에서는 명시적인 객체를 넣어 결정적으로 만듭니다.
- **빌드 타임 주입과 구분.** `NEXT_PUBLIC_*` 같은 값은 번들에 포함되므로 비밀 값이 아닙니다.

## 핵심 개념 5: 검증 비용과 운영

스키마 검증은 공짜가 아닙니다. 모든 요청의 모든 필드를 검사하면 비용이 쌓입니다. 판단 기준은 다음과 같습니다.

| 상황 | 검증 위치 | 이유 |
|---|---|---|
| HTTP 요청 본문 | 핸들러 진입점 | 신뢰 경계, 한 번만 |
| HTTP 응답 | 클라이언트의 fetch 래퍼 | 서버 변경 조기 감지 |
| 환경 변수 | 프로세스 시작 | 실패를 빨리 발견 |
| 내부 함수 호출 | 보통 생략 | 타입 시스템을 신뢰 |
| 고빈도 루프 | 경계에서 한 번 | 반복 검증 비용 제거 |
| 로컬 스토리지 | 읽는 시점 | 이전 버전 데이터 |

**경계에서 한 번, 내부에서는 타입을 신뢰합니다.** 내부 함수마다 `safeParse` 를 넣으면 코드가 방어적으로 변하고 성능도 나빠집니다. 대신 경계에서 검증된 타입을 만들어 내부로 전달하세요.

**오류 응답의 일관성.** 검증 실패를 400 으로, 서버 오류를 500 으로 구분합니다. 필드 경로와 메시지를 구조화해 클라이언트가 폼에 매핑할 수 있게 합니다.

**스키마 버전 관리.** 서버와 클라이언트가 다른 스키마를 배포하면 검증이 갑자기 실패할 수 있습니다. API 버전을 올리거나, 하위 호환 필드를 유지하고, 배포 순서를 정하세요.

**과대 payload 방어.** 거대한 JSON 을 검증하기 전에 본문 크기 제한을 둡니다. 검증 자체가 DoS 벡터가 되지 않도록 프레임워크의 body limit 을 함께 설정하세요.

**대안.** valibot·arktype·typia·effect Schema 등 다른 검증 라이브러리도 있습니다. 번들 크기, 성능, 타입 추론, 생태계를 비교해 선택하세요. 중요한 것은 라이브러리가 아니라 **경계에서 검증한다는 원칙**입니다.

## 실무에서는

**API 계약의 단일 진실.** 서버와 클라이언트가 같은 스키마 패키지를 공유하면 응답 모양이 바뀔 때 양쪽에서 컴파일 오류가 납니다. 모노레포에서 `packages/contracts` 로 분리하는 패턴이 일반적입니다.

**폼 검증 공유.** 같은 스키마를 브라우저 폼 검증과 서버 검증에 함께 씁니다. 클라이언트 검증은 UX, 서버 검증은 보안입니다. 둘 다 필요합니다.

**웹훅·이벤트.** 외부 시스템의 웹훅은 언제든 모양이 바뀔 수 있습니다. `discriminatedUnion` 으로 이벤트 타입을 검증하고, 알 수 없는 타입은 로그를 남기고 무시합니다.

**마이그레이션.** 로컬 스토리지나 큐에 이전 버전 데이터가 남아 있을 수 있습니다. 스키마에 기본값·변환을 넣거나, 버전 필드로 분기하세요.

**테스트.** 유효한 입력, 경계값, 누락 필드, 잘못된 타입, 과대 payload 를 테이블로 만들어 검증합니다. `safeParse` 결과의 `success` 뿐 아니라 오류 경로까지 확인하세요.

▶ 오른쪽 IDE의 `examples/01_api_payload.ts` 를 실행해 보세요. 주문 응답의 성공·실패 검증과 `z.infer` 타입 사용을 확인합니다. 이어서 `examples/02_env.ts` 에서 환경 변수 검증과 기본값·변환을, `examples/03_webhook.ts` 에서 판별 유니온 웹훅 처리를 실행해 보세요.

## 정리

- TypeScript 타입은 런타임에 지워지므로 외부 데이터를 검증하지 못합니다.
- HTTP·환경 변수·스토리지·큐·SDK 등 모든 경계에서 검증합니다.
- zod 스키마에서 `z.infer` 로 타입을 추론해 타입과 검증을 한 곳에서 관리합니다.
- `parse` 는 실패 시 예외, `safeParse` 는 결과 값으로 실패를 다룹니다.
- `coerce`·`default`·`transform`·`refine` 으로 문자열 환경 변수와 필드 간 규칙을 처리합니다.
- 판별 유니온과 `never` 검사로 이벤트 처리를 빠짐없이 만듭니다.
- 검증은 경계에서 한 번, 내부에서는 타입을 신뢰합니다.
- 비밀 값 로깅·과대 payload·스키마 버전 불일치를 운영에서 고려합니다.

실습 과제(`exercise.ts`)에서는 회원가입 스키마를 작성하고 `parseSignup` 으로 성공·실패를 구조화합니다. 채점은 이메일·나이·플랜 검증, 기본값, 여러 오류의 동시 보고를 확인합니다.

## 다음 강의 예고

검증을 통과한 값도 실패할 수 있습니다. 네트워크 오류, 재고 부족, 결제 거절처럼 **예상된 실패**를 어떻게 표현할지가 다음 주제입니다. [에러 처리와 브랜드 타입](/courses/typescript/05-practical-typescript/03-error-handling-branded)에서는 예외와 Result 패턴을 비교하고, 브랜드 타입으로 검증된 값을 도메인 타입으로 승격하는 방법을 배웁니다.

## 더 읽을거리

- [zod 공식 문서](https://zod.dev/)
- [zod — Basic usage](https://zod.dev/basics)
- [TypeScript Handbook — Narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html)
- [OWASP — Input Validation](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html)
