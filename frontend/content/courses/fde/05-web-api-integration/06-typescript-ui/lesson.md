---
title: "TypeScript와 데모 UI: 타입·React·API 상태·빠른 시연"
summary: "고객에게 통합 결과를 보여 줄 최소한의 데모 UI를 TypeScript와 React로 만듭니다. API 응답 타입과 판별 유니온, React 컴포넌트와 props, 로딩·오류·빈 상태, fetch와 경쟁 조건, 접근성과 과설계를 피하는 기준을 익힙니다."
duration: 60
level: 초급
tags: [typescript, react, ui, fetch, async, demo, accessibility]
requiresKey: false
objectives:
  - API 응답을 TypeScript 타입과 판별 유니온으로 표현할 수 있다
  - typed props로 React 컴포넌트를 만들고 목록·조건부 렌더링을 작성할 수 있다
  - 로딩·오류·빈 상태를 포함한 비동기 UI 상태를 설계할 수 있다
  - fetch의 경쟁 조건·취소·오류 처리를 설명할 수 있다
  - 데모 UI의 범위를 정하고 접근성·과설계를 균형 있게 판단할 수 있다
---

## 왜 필요한가요?

FDE가 고객에게 "데이터를 가져와 주문 상태를 보여 주는 화면"을 시연하려 합니다. 백엔드는 준비됐지만 화면이 없으면 고객은 가치를 이해하기 어렵습니다. 반대로 멋진 디자인 시스템을 만들기 시작하면 며칠이 사라집니다. 필요한 것은 **빠르게 만들고, 실제 데이터로 보여 주고, 실패 상태까지 보여 주는 작은 UI**입니다.

TypeScript는 API 응답의 모양을 코드로 고정해, 필드 이름이 바뀌거나 상태 값이 늘었을 때 컴파일 단계에서 알려 줍니다. React는 상태에 따라 화면을 선언적으로 그립니다. 이 강의는 둘을 최소한으로 조합해 **시연 가능한 데모**를 만드는 법을 다룹니다.

## 핵심 개념 1: 타입으로 API 계약 고정하기

```ts
type OrderStatus = "PAID" | "SHIPPED" | "DELIVERED" | "CANCELLED";

interface Order {
  orderId: string;
  status: OrderStatus;
  amountCents: number;
  customerName: string;
}

interface OrderListResponse {
  data: Order[];
  meta: { nextCursor: string | null };
}
```

- 문자열 리터럴 유니온은 허용 값을 컴파일러가 검사합니다. `status: "PAID"` 대신 `"paid"`를 쓰면 오류가 납니다.
- `interface`는 객체 모양, `type`은 유니온·교차·매핑 타입에 유용합니다.
- API 응답은 **런타임 검증**이 필요합니다. TypeScript 타입은 컴파일 후 사라지므로, 서버가 잘못된 JSON을 보내면 타입은 거짓말을 합니다. `zod` 같은 스키마로 검증하거나 최소한 필수 필드를 확인합니다.
- `any` 대신 `unknown`을 쓰고, 타입 가드로 좁힙니다.

▶ 오른쪽 IDE의 `examples/01_types.ts`를 실행해 보세요. 문자열 리터럴 유니온과 판별 유니온으로 상태를 표현하고, `never`를 이용한 exhaustive check가 새 상태 추가를 어떻게 잡아내는지 볼 수 있습니다.

```ts
function isOrder(value: unknown): value is Order {
  if (typeof value !== "object" || value === null) return false;
  const o = value as Record<string, unknown>;
  return typeof o.orderId === "string" && typeof o.amountCents === "number";
}
```

### TypeScript 문법 최소한

데모 UI에 필요한 문법은 많지 않습니다.

```ts
type Id = string;
type Page<T> = { items: T[]; nextCursor: string | null };
type NewOrder = Omit<Order, "orderId">;

function first<T>(items: T[]): T | undefined {
  return items[0];
}

const config = {
  apiUrl: "https://api.example",
  timeoutMs: 5000,
} satisfies { apiUrl: string; timeoutMs: number };
```

- `type`과 `interface`는 객체 모양을 표현합니다. 유니온·매핑 타입은 `type`이 편합니다.
- 제네릭(`Page<T>`)은 컨테이너 타입을 재사용합니다.
- `Omit`·`Pick`·`Partial` 같은 유틸리티 타입으로 파생 타입을 만듭니다.
- `satisfies`는 값의 타입을 추론하면서 계약을 검사합니다.
- `readonly`·`as const`로 변경을 막고 리터럴 타입을 보존합니다.
- `unknown`은 "아직 모르는 값"입니다. `any`처럼 아무 연산이나 허용하지 않으므로, 검증 후 좁혀야 합니다.

런타임 검증은 `zod` 같은 스키마로 코드화할 수 있습니다.

```ts
import { z } from "zod";

const OrderSchema = z.object({
  orderId: z.string(),
  status: z.enum(["PAID", "SHIPPED", "DELIVERED", "CANCELLED"]),
  amountCents: z.number().int().nonnegative(),
  customerName: z.string(),
});

const OrderListSchema = z.object({
  data: z.array(OrderSchema),
  meta: z.object({ nextCursor: z.string().nullable() }),
});

const body = OrderListSchema.parse(await res.json());
```

검증 실패는 사용자에게 "데이터 형식이 올바르지 않습니다"로 알리고, 개발 로그에는 어떤 필드가 왜 실패했는지 남깁니다. 외부 API 응답은 우리가 통제할 수 없으므로, 타입 단언(`as`)만 두는 것보다 런타임 검증이 안전합니다.

## 핵심 개념 2: 판별 유니온으로 상태 표현하기

비동기 UI는 로딩·성공·오류·빈 상태가 있습니다. 불리언 여러 개(`isLoading`, `isError`, `data`)로 표현하면 모순된 상태가 생깁니다.

```ts
type LoadState =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; orders: Order[] };
```

- `kind`라는 공통 필드로 구분하는 것이 **판별 유니온**입니다.
- `switch (state.kind)`로 좁히면 각 분기에서 필요한 필드만 접근할 수 있습니다.
- `never`를 이용한 exhaustive check로 새 상태를 추가했을 때 처리를 빠뜨리지 않게 합니다.

```ts
function describe(state: LoadState): string {
  switch (state.kind) {
    case "loading":
      return "불러오는 중...";
    case "error":
      return `오류: ${state.message}`;
    case "ready":
      return state.orders.length === 0 ? "주문이 없습니다" : `${state.orders.length}건`;
    default: {
      const _exhaustive: never = state;
      return _exhaustive;
    }
  }
}
```

> [!TIP]
> `isLoading`·`isError`·`data`를 각각 두면 "로딩이면서 동시에 오류" 같은 불가능한 상태를 만들 수 있습니다. 판별 유니온은 **가능한 상태를 정확히 하나로** 제한합니다.

## 핵심 개념 3: React 컴포넌트와 props

```tsx
function OrderCard({ order }: { order: Order }) {
  const label: Record<OrderStatus, string> = {
    PAID: "결제 완료",
    SHIPPED: "배송 중",
    DELIVERED: "배송 완료",
    CANCELLED: "취소",
  };

  return (
    <article>
      <h3>{order.orderId}</h3>
      <p>{order.customerName}</p>
      <p>{label[order.status]}</p>
      <p>{(order.amountCents / 100).toLocaleString("ko-KR")}원</p>
    </article>
  );
}
```

- props 타입을 명시하면 컴포넌트 사용처에서 누락·오타를 잡습니다.
- 목록은 `orders.map((o) => <OrderCard key={o.orderId} order={o} />)`처럼 **안정적인 key**를 씁니다. 인덱스를 key로 쓰면 재정렬·삭제에서 상태가 꼬일 수 있습니다.
- 조건부 렌더링은 `state.kind`별로 나눕니다.
- 컴포넌트는 가능하면 **표현**에 집중하고, fetch·업무 규칙은 훅이나 상위 컴포넌트로 분리합니다.

> [!WARNING]
> `dangerouslySetInnerHTML`로 서버 문자열을 그대로 넣지 않습니다. XSS 위험이 있습니다. React는 기본적으로 텍스트를 이스케이프하지만, HTML을 직접 주입하면 보호가 사라집니다.

▶ 오른쪽 IDE의 `examples/02_component.tsx`를 실행해 보세요. typed props를 받는 `OrderCard`를 서버에서 정적 HTML로 렌더링해, 브라우저 없이도 컴포넌트 출력을 확인할 수 있습니다.

## 핵심 개념 4: fetch와 비동기 상태

```tsx
async function loadOrders(signal: AbortSignal): Promise<LoadState> {
  try {
    const res = await fetch("/api/orders", { signal });
    if (!res.ok) return { kind: "error", message: `HTTP ${res.status}` };
    const body = (await res.json()) as OrderListResponse;
    return { kind: "ready", orders: body.data };
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") {
      return { kind: "error", message: "요청이 취소되었습니다" };
    }
    return { kind: "error", message: "네트워크 오류" };
  }
}
```

- `res.ok`를 확인합니다. `fetch`는 4xx/5xx에도 reject하지 않습니다.
- JSON 파싱은 실패할 수 있습니다. `try/catch`로 감쌉니다.
- `AbortController`로 컴포넌트 언마운트·새 요청 시 이전 요청을 취소합니다.
- 빠르게 검색어를 바꾸면 이전 요청이 늦게 도착해 최신 결과를 덮어쓸 수 있습니다. 요청 ID나 `AbortController`로 **경쟁 조건**을 막습니다.
- 로딩 중에는 스피너만 보여 주지 말고, 이전 데이터가 있으면 유지하면서 "새로 고치는 중"을 표시하는 편이 낫습니다.

▶ 오른쪽 IDE의 `examples/03_fetch_state.tsx`를 실행해 보세요. 가짜 `Fetcher`로 응답을 주입해 `loading → ready` 상태 전이와 `describe`의 결과를 확인할 수 있습니다.

### 경쟁 조건

검색어를 빠르게 바꾸면 요청 A(느림)와 B(빠름)가 순서대로 도착하지 않을 수 있습니다. B의 결과가 먼저 화면에 뜬 뒤 A가 늦게 도착해 덮어쓰면, 사용자는 잘못된 결과를 봅니다.

```tsx
useEffect(() => {
  const controller = new AbortController();
  let cancelled = false;

  loadOrders(controller.signal).then((next) => {
    if (!cancelled) setState(next);
  });

  return () => {
    cancelled = true;
    controller.abort();
  };
}, [query]);
```

- `AbortController`로 이전 요청을 취소합니다.
- 취소 후 응답이 와도 상태를 업데이트하지 않도록 `cancelled` 플래그를 둡니다.
- 요청에 순번을 붙여 최신 순번만 반영하는 방법도 있습니다.
- 중복 클릭은 버튼 비활성화·디바운스로 줄입니다.

## 핵심 개념 5: 데모 UI의 범위

데모는 제품이 아닙니다. 목표는 **고객이 가치를 이해하고 다음 결정을 내리게 하는 것**입니다.

- **한 화면, 한 이야기**: 주문 목록 → 상태 필터 → 상세 정도로 좁힙니다.
- **진짜 데이터**: 가짜 Lorem Ipsum보다 고객의 실제 주문·배송 데이터가 설득력이 큽니다. 개인정보는 마스킹합니다.
- **실패도 보여 주기**: 로딩·빈 목록·오류·권한 없음 상태를 시연합니다. 실제 서비스에서 중요한 부분입니다.
- **접근성**: 시맨틱 HTML, 폼 라벨, 키보드 포커스, 색 대비를 최소한으로 지킵니다.
- **과설계 금지**: 디자인 시스템·상태 관리 라이브러리·라우팅을 처음부터 넣지 않습니다. 필요해질 때 추가합니다.
- **재사용 가능한 경계**: 데모 코드와 실제 제품 코드를 섞지 않습니다. 데모임을 명확히 표시하고, 프로덕션으로 가져갈 부분과 버릴 부분을 구분합니다.

## 핵심 개념 6: 접근성과 데모 체크리스트

데모라도 접근성의 기본은 지킵니다.

- 버튼은 `<button>`, 링크는 `<a>`를 씁니다. 클릭 가능한 `<div>`는 키보드 포커스·엔터 처리가 빠집니다.
- 입력에는 `<label>`을 연결하고, 오류 메시지를 `aria-describedby`로 연결합니다.
- 로딩 상태는 `aria-busy`, 오류는 `role="alert"`로 알립니다.
- 색만으로 상태를 구분하지 말고 텍스트·아이콘을 함께 씁니다.
- 키보드만으로 전체 흐름을 사용할 수 있는지 확인합니다.

데모 체크리스트는 다음과 같습니다.

| 항목 | 확인 |
|---|---|
| 시나리오 | 한 문장으로 설명되는가? |
| 데이터 | 실제 고객 데이터(마스킹)인가? |
| 상태 | 로딩·빈·오류·성공이 모두 있는가? |
| 상호작용 | 필터·상세·재시도가 동작하는가? |
| 타입 | API 응답과 props가 타입으로 고정됐는가? |
| 접근성 | 라벨·키보드·색 대비가 기본을 지키는가? |
| 범위 | 데모와 제품 코드가 분리됐는가? |

## 실무에서는

**API 주소와 환경을 설정으로 분리합니다.** `NEXT_PUBLIC_API_URL` 같은 빌드 타임 환경 변수, 또는 런타임 설정을 씁니다. 데모에서 운영 API를 직접 호출하지 않도록 테스트 데이터·읽기 전용 계정을 준비합니다.

**에러 메시지를 사용자 행동으로 바꿉니다.** "500"이 아니라 "주문을 불러오지 못했습니다. 잠시 후 다시 시도해 주세요"와 재시도 버튼을 제공합니다.

**로딩·빈 상태를 구분합니다.** "아직 불러오지 않음", "불러오는 중", "데이터 없음", "오류"는 서로 다른 화면입니다. 스피너 하나로 모두 처리하면 사용자는 기다려야 하는지, 데이터가 없는지 알 수 없습니다. 이전 데이터가 있으면 유지하고 새로 고치는 중임을 표시하면 체감 지연이 줄어듭니다.

**경쟁 조건과 취소를 테스트합니다.** 느린 네트워크, 빠른 필터 변경, 언마운트, 중복 클릭을 재현합니다.

**타입과 런타임 검증을 함께.** TypeScript는 개발 시점을, zod/pydantic은 런타임을 지킵니다. 외부 API 응답은 특히 런타임 검증이 필요합니다.

**흔한 실수**를 정리합니다.

- API 응답을 `any`로 캐스팅합니다.
- `res.ok`를 확인하지 않습니다.
- 목록 key로 인덱스를 씁니다.
- 로딩·오류·빈 상태를 빼먹습니다.
- `dangerouslySetInnerHTML`로 외부 문자열을 넣습니다.
- 데모에 운영 데이터·실제 고객 개인정보를 넣습니다.
- 디자인 시스템부터 만들고 정작 시나리오가 없습니다.

```mermaid
stateDiagram-v2
    [*] --> Loading
    Loading --> Ready: 200 + data
    Loading --> Error: network / 4xx / 5xx
    Ready --> Loading: refresh
    Error --> Loading: retry
    Ready --> Empty: data.length == 0
    Empty --> Loading: refresh
```

## 정리

- TypeScript 타입으로 API 계약을 고정하고, 외부 응답은 런타임 검증으로 보완합니다. 타입은 컴파일 후 사라지므로 서버 응답을 그대로 믿지 않습니다.
- 로딩·오류·준비 상태는 판별 유니온으로 표현해 모순된 상태를 막습니다.
- React 컴포넌트는 typed props와 안정적인 key로 목록·조건부 렌더링을 작성합니다.
- fetch는 `res.ok`·JSON 파싱·취소·경쟁 조건을 처리하고, 실패를 사용자 행동으로 번역합니다.
- 데모는 한 화면·진짜 데이터·실패 상태·접근성에 집중하고, 디자인 시스템·과설계는 필요해질 때 도입합니다. 시연 전에 느린 네트워크·빈 목록·권한 없음·중복 클릭을 직접 재현해 보십시오.

## 다음 강의 예고

다음 모듈 [데이터 파이프라인과 온톨로지](/courses/fde/06-data-pipelines-ontology/01-etl-elt)에서는 API·파일로 들어온 데이터를 ETL/ELT로 적재하고, 품질 계약·오케스트레이션·엔티티 해석·비정형 추출로 이어지는 파이프라인을 만듭니다.

## 더 읽을거리

- [TypeScript Handbook — Narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html)
- [React — Describing the UI](https://react.dev/learn/describing-the-ui)
- [MDN — AbortController](https://developer.mozilla.org/ko/docs/Web/API/AbortController)
