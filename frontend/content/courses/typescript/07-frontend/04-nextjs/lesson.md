---
title: "Next.js App Router"
summary: "Next.js App Router의 서버 컴포넌트, 파일 라우팅, 서버 액션, Cache Components 기반 캐싱, Suspense 스트리밍을 다룹니다. 서버와 클라이언트의 경계를 타입으로 나누고 데이터 흐름을 설계합니다."
duration: 65
level: 고급
tags: [typescript, nextjs, app-router, server-components, server-actions, caching]
requiresKey: false
objectives:
  - "App Router의 파일 규칙과 정적·동적·catch-all 라우트 매칭을 설명할 수 있다"
  - "서버 컴포넌트와 클라이언트 컴포넌트의 경계를 나누고 props 직렬화 제약을 지킬 수 있다"
  - "서버 액션에서 인증·권한·검증을 수행하고 안전한 반환값을 설계할 수 있다"
  - "use cache·cacheLife·cacheTag와 updateTag·revalidateTag의 차이를 구분해 캐시를 무효화할 수 있다"
  - "Suspense와 스트리밍으로 느린 데이터를 분리하고 부분 실패 UI를 설계할 수 있다"
---

## 왜 필요한가요?

Next.js App Router는 "서버에서 렌더링하고 클라이언트에서 상호작용한다"는 익숙한 구도를 파일 구조와 컴포넌트 경계로 밀어붙입니다. 페이지는 기본이 서버 컴포넌트이고, `useState`가 필요한 곳에만 `"use client"`를 붙입니다. 데이터 fetching도 클라이언트 `useEffect`가 아니라 서버에서 직접 합니다.

```tsx
// app/orders/[id]/page.tsx
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const order = await getOrder(id);
  if (!order) notFound();
  return <OrderDetail order={order} />;
}
```

처음 보면 단순해 보이지만, 경계를 잘못 나누면 다음과 같은 문제가 생깁니다.

- 서버 컴포넌트에서 `useState`를 써서 빌드가 실패합니다.
- 클라이언트 컴포넌트에 함수·Date·Class 인스턴스를 props로 넘겨 직렬화 오류가 납니다.
- `params`가 Promise라는 사실을 놓쳐 `undefined`를 읽습니다.
- 서버 액션이 공개 POST 엔드포인트라는 점을 잊어 권한 검사를 빼먹습니다.
- 캐시를 `use cache`로 감쌌는데 사용자별 데이터라 다른 사용자에게 노출됩니다.

이번 강의는 Next.js 16의 App Router를 기준으로 **서버/클라이언트 경계, 라우팅, 액션, 캐싱, 스트리밍**을 정리합니다. 실행 환경에 Next 서버가 없으므로 라우팅 매처·태그 캐시·스트림을 순수 로직으로 실습하지만, 개념과 코드는 실제 App Router에 그대로 대응합니다.

## 핵심 개념 1: 파일 라우팅

App Router의 경로는 `app` 디렉터리의 폴더 구조로 결정됩니다.

| 파일 | 역할 |
|---|---|
| `layout.tsx` | 하위 세그먼트를 감싸는 공통 레이아웃. 상태를 유지합니다. |
| `page.tsx` | 해당 경로의 화면. 라우트를 공개합니다. |
| `loading.tsx` | 세그먼트 로딩 UI(Suspense 경계) |
| `error.tsx` | 오류 경계. 클라이언트 컴포넌트여야 합니다. |
| `not-found.tsx` | `notFound()` 호출 시 표시 |
| `route.ts` | API 라우트 핸들러 |
| `template.tsx` | 탐색마다 새로 마운트되는 레이아웃 |

폴더 이름이 곧 URL 세그먼트입니다. `(group)`은 URL에 포함되지 않는 그룹이고, `_folder`는 라우팅에서 제외됩니다.

### 동적 세그먼트

```tsx
// app/orders/[id]/page.tsx
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <h1>주문 {id}</h1>;
}
```

`[id]`는 한 세그먼트를, `[...slug]`는 여러 세그먼트를 배열로 받습니다. `[[...slug]]`는 빈 경로도 매칭합니다.

| 패턴 | `/orders/A-1` | `/docs/a/b` | `/shop` |
|---|---|---|---|
| `orders/[id]` | `{ id: "A-1" }` | — | — |
| `docs/[...slug]` | — | `{ slug: ["a","b"] }` | — |
| `shop/[[...slug]]` | — | — | `{ slug: undefined }` |

**정적 라우트가 동적 라우트보다 우선합니다.** `/orders/new`와 `/orders/[id]`가 함께 있으면 `/orders/new`가 이깁니다. 매칭 우선순위를 직접 구현하면 정적 > 동적 > catch-all > optional catch-all 순으로 점수를 매기면 됩니다.

`params`와 `searchParams`는 **Promise**입니다. Next.js 15부터 비동기로 바뀌었고, 16에서도 동기 접근은 권장되지 않습니다.

```tsx
type PageProps = {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
};

export default async function Page({ params, searchParams }: PageProps) {
  const { id } = await params;
  const query = await searchParams;
  const status = Array.isArray(query.status) ? query.status[0] : query.status;
}
```

타입은 `PageProps<'/orders/[id]'>` 같은 헬퍼로 생성할 수 있습니다. 라우트 타입이 바뀌면 컴파일에서 알려 줍니다.

### 정적 생성

`generateStaticParams`는 동적 세그먼트의 값을 빌드 시점에 알려 줍니다.

```tsx
export async function generateStaticParams() {
  const orders = await listOrderIds();
  return orders.map((order) => ({ id: order.id }));
}
```

모든 요청을 정적으로 만들 수 없습니다. 사용자별 데이터·검색 결과·실시간 재고는 요청 시 렌더링해야 합니다. 이 판단이 캐싱 설계의 출발점입니다.

## 핵심 개념 2: 서버 컴포넌트와 클라이언트 컴포넌트

서버 컴포넌트는 서버에서만 실행되고, 브라우저로 JavaScript가 전송되지 않습니다. DB·파일·비밀 키에 직접 접근할 수 있습니다.

```tsx
// 서버 컴포넌트 (기본)
import { db } from "@/lib/db";

export default async function OrdersPage() {
  const orders = await db.query("select * from orders limit 20");
  return <OrderList orders={orders} />;
}
```

클라이언트 컴포넌트는 `"use client"`를 파일 맨 위에 붙입니다. 상태·이벤트·브라우저 API가 필요할 때만 사용합니다.

```tsx
"use client";

import { useState } from "react";

export function FilterBar({ initial }: { initial: string }) {
  const [status, setStatus] = useState(initial);
  return (
    <select value={status} onChange={(event) => setStatus(event.currentTarget.value)}>
      <option value="all">전체</option>
      <option value="paid">결제</option>
    </select>
  );
}
```

경계를 넘는 props는 **직렬화 가능**해야 합니다. 함수·Symbol·Class 인스턴스·`Date`(일부 지원) 를 넘기면 오류가 나거나 의도와 다르게 동작합니다.

```mermaid
flowchart LR
    A["서버 컴포넌트<br/>DB·비밀 키"] -->|"직렬화 가능 props"| B["클라이언트 컴포넌트<br/>상태·이벤트"]
    B -->|"서버 액션 호출"| C["서버"]
    C -->|"RSC payload"| B
```

| 경계 | 서버 컴포넌트 | 클라이언트 컴포넌트 |
|---|---|---|
| 실행 위치 | 서버 | 서버(초기 HTML) + 브라우저 |
| 상태·이벤트 | 불가 | 가능 |
| DB 접근 | 가능 | 불가(API 경유) |
| 번들 크기 | 전송 안 됨 | 전송됨 |
| `async` 컴포넌트 | 가능 | 불가 |

**경계는 가능한 한 아래로.** 페이지 전체를 클라이언트로 만들면 서버 컴포넌트의 이점을 잃습니다. 필터·모달·입력처럼 상호작용이 필요한 말단만 클라이언트로 분리하세요.

## 핵심 개념 3: 서버 액션

서버 액션은 `"use server"`가 붙은 함수입니다. 폼 제출이나 클라이언트 이벤트에서 호출하면 서버에서 실행됩니다.

```ts
// app/orders/actions.ts
"use server";

import { revalidatePath } from "next/cache";
import { z } from "zod";
import { auth } from "@/lib/auth";
import { db } from "@/lib/db";

const CreateOrderSchema = z.object({
  customerId: z.string().min(1),
  amount: z.coerce.number().int().positive(),
});

export async function createOrder(formData: FormData) {
  const session = await auth();
  if (!session) throw new Error("Unauthorized");

  const parsed = CreateOrderSchema.safeParse({
    customerId: formData.get("customerId"),
    amount: formData.get("amount"),
  });
  if (!parsed.success) return { ok: false, issues: parsed.error.issues };

  const order = await db.order.create({ data: parsed.data, userId: session.user.id });
  revalidatePath("/orders");
  return { ok: true, orderId: order.id };
}
```

중요한 사실은 **서버 액션이 공개 POST 엔드포인트**라는 점입니다. UI에서 폼을 숨겨도 요청을 직접 보낼 수 있습니다. 그래서 다음을 서버에서 다시 확인합니다.

- **인증**: 세션이 있는가
- **권한**: 이 사용자가 이 자원을 변경할 수 있는가
- **검증**: 입력이 스키마에 맞는가
- **소유권**: 클라이언트가 보낸 ID가 실제로 그 사용자의 것인가

```ts
// 금지: 클라이언트가 보낸 userId 를 그대로 신뢰
const userId = formData.get("userId");

// 권장: 세션에서 사용자 ID 를 읽고, 대상 자원의 소유권을 DB 에서 확인
const session = await auth();
const order = await db.order.findUnique({ where: { id: orderId } });
if (order?.userId !== session.user.id) throw new Error("Forbidden");
```

Next.js는 CSRF(Origin 검사), 본문 크기 제한(기본 1MB), 액션 ID 암호화를 기본 제공하지만, 애플리케이션 수준의 인가를 대신하지 않습니다.

### 폼과 `useActionState`

React 19의 `useActionState`로 액션 결과와 진행 상태를 폼에 연결합니다.

```tsx
"use client";

import { useActionState } from "react";

export function OrderForm({ action }: { action: (state: State, form: FormData) => Promise<State> }) {
  const [state, formAction, pending] = useActionState(action, { ok: false } as State);
  return (
    <form action={formAction}>
      <input name="customerId" />
      <input name="amount" inputMode="numeric" />
      <button disabled={pending}>주문</button>
      {state.ok ? <p role="status">저장되었습니다</p> : null}
      {!state.ok && state.issues ? <p role="alert">{state.issues[0]?.message}</p> : null}
    </form>
  );
}
```

서버 액션은 클라이언트에서 **순차적으로 디스패치**됩니다. `Promise.all`로 여러 액션을 병렬 실행하려 해도 큐에 쌓입니다. 병렬 작업이 필요하면 하나의 액션 안에서 처리하거나 서버 컴포넌트·라우트 핸들러를 사용하세요.

`redirect`는 제어 흐름 예외입니다. `try/catch`로 감싸면 리다이렉트가 삼켜질 수 있으므로, `redirect` 호출은 `try` 밖에 두거나 다시 던집니다.

```ts
await db.order.delete({ where: { id } });
revalidatePath("/orders");
redirect("/orders");   // 이후 코드는 실행되지 않습니다
```

## 핵심 개념 4: 캐싱과 Cache Components

Next.js 16의 Cache Components는 `cacheComponents: true`로 켭니다. `use cache` 지시어를 붙인 함수·컴포넌트의 결과를 캐시하고, `cacheLife`로 수명을, `cacheTag`로 무효화 태그를 붙입니다.

```ts
// app/lib/data.ts
import { cacheLife, cacheTag } from "next/cache";

export async function getOrders() {
  "use cache";
  cacheLife("hours");
  cacheTag("orders");
  return db.order.findMany({ take: 20 });
}
```

| API | 역할 |
|---|---|
| `use cache` | 함수·컴포넌트 결과를 캐시 |
| `cacheLife(profile)` | 캐시 수명 프로필(`seconds`·`minutes`·`hours`·`days` 등) |
| `cacheTag(tag)` | 무효화용 태그 부여 |
| `updateTag(tag)` | 태그를 즉시 만료. 같은 요청에서 재렌더 |
| `revalidateTag(tag)` | 태그를 무효화. 프로필에 따라 백그라운드 갱신 |
| `revalidatePath(path)` | 경로 단위 무효화 |
| `refresh()` | 현재 라우트의 RSC payload 재요청 |

`updateTag`는 "지금 사용자에게 최신 데이터를 보여 줘야 하는" 변경에, `revalidateTag`는 "곧 갱신되면 되는" 목록에 적합합니다. `revalidateTag`는 stale-while-revalidate 프로필에서 응답에 재렌더를 포함하지 않을 수 있습니다.

```mermaid
flowchart LR
    A["요청"] --> B{"use cache?"}
    B -->|"예"| C["캐시 조회"]
    C -->|"hit"| D["캐시된 RSC"]
    C -->|"miss"| E["렌더 후 저장"]
    B -->|"아니오"| F["매 요청 렌더"]
    E --> D
    F --> D
    G["updateTag·revalidateTag"] --> C
```

### 캐시하면 안 되는 것

`use cache`는 함수 인자와 상위 스코프 값을 캐시 키에 포함합니다. 사용자 ID·세션·쿠키를 읽는 함수를 그대로 캐시하면 **사용자 간 데이터가 섞일 수 있습니다.**

```ts
// 위험: 세션을 읽지만 캐시 키에 사용자 ID 가 없음
export async function getMyOrders() {
  "use cache";
  const session = await auth();
  return db.order.findMany({ where: { userId: session.user.id } });
}
```

사용자별 데이터는 캐시하지 않거나, 사용자 ID를 인자로 받아 키에 포함합니다. 쿠키·헤더를 읽는 순간 요청 시 렌더링으로 전환될 수 있으므로, 정적 shell과 사용자별 영역을 분리하세요.

## 핵심 개념 5: 스트리밍과 Suspense

느린 데이터를 페이지 전체의 차단 요소로 두지 않습니다. 정적 shell을 먼저 보내고, 느린 부분은 `<Suspense>` 경계로 스트리밍합니다.

```tsx
import { Suspense } from "react";

export default function Page() {
  return (
    <>
      <h1>대시보드</h1>
      <Suspense fallback={<p>최근 주문 불러오는 중…</p>}>
        <RecentOrders />
      </Suspense>
      <Suspense fallback={<p>추천 상품 불러오는 중…</p>}>
        <Recommendations />
      </Suspense>
    </>
  );
}
```

`RecentOrders`가 느려도 `Recommendations`와 shell은 먼저 도착합니다. 스트리밍은 TTFB를 줄이고 체감 속도를 높입니다.

```tsx
async function RecentOrders() {
  const orders = await getRecentOrders();   // 캐시하지 않는 요청별 데이터
  return <ul>{orders.map((order) => <li key={order.id}>{order.id}</li>)}</ul>;
}
```

캐시하지 않는 데이터는 `Suspense`로 감싸야 합니다. 그렇지 않으면 라우트 전체가 데이터를 기다리며 "blocking route"가 됩니다. 개발 모드에서는 이런 문제를 알려 주는 오버레이가 표시됩니다.

### 부분 실패

스트리밍은 이미 보낸 HTML을 되돌릴 수 없습니다. 섹션별로 `error.tsx` 경계를 두거나, 컴포넌트 안에서 오류를 값으로 처리해 부분 실패 UI를 보여 주세요.

```tsx
async function Recommendations() {
  try {
    const items = await getRecommendations();
    return <RecommendationList items={items} />;
  } catch {
    return <p role="status">추천을 불러오지 못했습니다</p>;
  }
}
```

전체 페이지 오류는 `error.tsx`가 잡지만, 스트리밍 중 오류는 이미 전송된 shell을 유지한 채 해당 경계만 대체합니다.

## 핵심 개념 6: 데이터 접근과 성능

서버 컴포넌트에서 DB를 직접 호출하면 네트워크 왕복이 줄어듭니다. 대신 **폭포(waterfall)** 를 피해야 합니다.

```tsx
// 순차: 두 번 기다림
const user = await getUser(id);
const orders = await getOrders(user.id);

// 병렬: 서로 독립적이면 동시에
const [user, settings] = await Promise.all([getUser(id), getSettings(id)]);
```

`React.cache`로 같은 요청 안에서 중복 호출을 제거할 수 있습니다.

```ts
import { cache } from "react";

export const getUser = cache(async (id: string) => db.user.findUnique({ where: { id } }));
```

`cache`는 **요청 단위** 메모이제이션입니다. 여러 컴포넌트가 같은 사용자를 조회해도 DB 호출은 한 번입니다. `use cache`(영속 캐시)와 목적이 다릅니다.

| 도구 | 범위 | 용도 |
|---|---|---|
| `React.cache` | 요청 1회 | 중복 조회 제거 |
| `use cache` | 요청 간 | 공유 가능한 데이터 캐시 |
| TanStack Query | 클라이언트 세션 | 상호작용 후 재검증 |
| CDN 캐시 | 전 세계 | 공개·비사용자 데이터 |

**데이터 접근 계층(DAL)을 두세요.** 서버 컴포넌트·액션·라우트 핸들러가 같은 함수를 쓰면 권한 검사와 캐시 태그를 한 곳에서 관리할 수 있습니다.

```ts
// lib/orders.ts
export async function getOrderForUser(orderId: string, userId: string) {
  const order = await db.order.findUnique({ where: { id: orderId } });
  if (!order || order.userId !== userId) return null;
  return order;
}
```

## 실무에서는

**`"use client"`를 파일 최상단에만.** 중간에 붙이면 모듈 그래프가 예상과 달라집니다. 클라이언트 경계는 작게 유지하세요.

**비밀 값은 서버에만.** `NEXT_PUBLIC_` 접두사가 붙은 환경 변수는 번들에 포함됩니다. API 키·DB URL에 붙이지 마세요.

**캐시 키에 사용자·테넌트 포함.** `use cache` 함수의 인자로 사용자 ID를 받거나, 사용자별 데이터는 캐시하지 않습니다.

**액션 반환값 최소화.** DB 행 전체를 반환하면 클라이언트 번들·로그에 민감 정보가 흘러갈 수 있습니다. UI에 필요한 필드만 반환하세요.

**에러 메시지 일반화.** 서버 액션에서 던진 예외 메시지가 그대로 노출되지 않도록 사용자용 메시지와 로그를 분리합니다.

**캐시 무효화 테스트.** 생성·수정·삭제 후 목록·상세·요약이 갱신되는지 확인합니다. 태그가 빠지면 오래된 데이터가 남습니다.

**배포 환경 확인.** 자체 호스팅과 관리형 플랫폼은 캐시 핸들러·이미지 최적화·엣지 동작이 다를 수 있습니다. `next.config.ts`와 배포 문서를 확인하세요.

▶ 오른쪽 IDE의 `examples/01_routing.ts` 를 실행해 보세요. 정적·동적·catch-all 매칭과 `generateStaticParams`, searchParams 정규화를 확인합니다. 이어서 `examples/02_server_actions.ts` 에서 인증·권한·검증·태그 무효화를, `examples/03_streaming.ts` 에서 shell과 섹션 스트리밍을 확인하세요.

## 정리

- App Router는 폴더 구조로 라우팅하며, `layout`·`page`·`loading`·`error`·`route` 파일이 역할을 나눕니다.
- 정적 라우트가 동적 라우트보다 우선하고, `params`·`searchParams`는 Promise입니다.
- 페이지는 기본이 서버 컴포넌트이며, 상태·이벤트가 필요한 말단만 `"use client"`로 분리합니다.
- 서버 액션은 공개 POST 엔드포인트이므로 인증·권한·검증·소유권 확인을 서버에서 수행합니다.
- `use cache`·`cacheLife`·`cacheTag`로 캐시하고, `updateTag`·`revalidateTag`·`revalidatePath`로 무효화합니다.
- 사용자별 데이터는 캐시 키에 사용자 ID를 포함하거나 캐시하지 않습니다.
- 느린 데이터는 `Suspense`로 스트리밍하고, 섹션별 부분 실패 UI를 둡니다.
- `React.cache`는 요청 단위 중복 제거, `use cache`는 요청 간 캐시입니다.

실습 과제(`exercise.ts`)에서는 App Router 매처, 태그 캐시, 서버 액션을 구현합니다. 정적 우선 매칭, optional catch-all의 `undefined`, 태그 단위 무효화, 인증·권한·검증 순서를 채점합니다.

## 다음 강의 예고

서버와 클라이언트를 오가며 데이터를 다뤘으니, 사용자가 직접 입력하는 화면을 단단하게 만들어야 합니다. [폼·검증·접근성](/courses/typescript/07-frontend/05-forms-accessibility)에서는 제어·비제어 컴포넌트, 서버와 공유하는 스키마 검증, ARIA와 키보드 내비게이션을 다룹니다.

## 더 읽을거리

- [Next.js — App Router](https://nextjs.org/docs/app)
- [Next.js — Dynamic Route Segments](https://nextjs.org/docs/app/api-reference/file-conventions/dynamic-routes)
- [Next.js — Server Actions](https://nextjs.org/docs/app/guides/server-actions)
- [Next.js — Caching](https://nextjs.org/docs/app/getting-started/caching)
- [Next.js — use cache](https://nextjs.org/docs/app/api-reference/directives/use-cache)
- [React — Server Functions](https://react.dev/reference/rsc/server-functions)
