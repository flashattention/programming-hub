---
title: "상태 관리와 데이터 패칭"
summary: "서버 상태와 클라이언트 상태를 구분하고, TanStack Query의 캐시·신선도·무효화와 Zustand의 전역 상태를 비교합니다. 낙관적 업데이트와 캐시 키 설계까지 실무 데이터 흐름을 정리합니다."
duration: 60
level: 중급
tags: [typescript, react, tanstack-query, zustand, state, caching]
requiresKey: false
objectives:
  - "서버 상태와 클라이언트 상태를 구분하고 각각에 맞는 도구를 선택할 수 있다"
  - "queryKey·staleTime·gcTime을 이해하고 캐시 키를 계층적으로 설계할 수 있다"
  - "무효화·낙관적 업데이트·롤백으로 변경 후 화면을 일관되게 유지할 수 있다"
  - "Zustand 스토어에서 파생 상태를 셀렉터로 계산하고 구독을 정리할 수 있다"
  - "로딩·에러·빈 상태를 캐시 상태와 연결해 UI를 설계할 수 있다"
---

## 왜 필요한가요?

React 앱이 복잡해질수록 "이 값은 어디에 있어야 하는가"가 어려워집니다. 서버에서 온 주문 목록을 `useState`에 복사하고, 필터를 바꿀 때마다 다시 fetch하고, 주문을 수정한 뒤 목록과 상세를 각각 갱신하면 금세 불일치가 생깁니다.

```tsx
// 흔한 중복 상태: 서버 데이터를 컴포넌트 상태로 복사
const [orders, setOrders] = useState<Order[]>([]);
useEffect(() => {
  fetch("/api/orders").then((res) => res.json()).then(setOrders);
}, []);

// 다른 곳에서 주문을 수정해도 이 목록은 그대로입니다.
```

서버 데이터는 **내 것이 아닙니다.** 다른 사용자가 바꿀 수 있고, 캐시가 언제 낡았는지 관리해야 합니다. 반면 UI 상태(모달 열림, 선택된 탭, 장바구니)는 클라이언트가 소유합니다. 두 종류를 같은 도구로 다루면 캐시 무효화·재시도·중복 요청을 직접 구현하게 됩니다.

이번 강의는 **서버 상태는 TanStack Query, 클라이언트 상태는 Zustand**라는 역할 분리를 기준으로, 캐시 키·신선도·무효화·낙관적 업데이트를 다룹니다. 라이브러리 사용법보다 "언제 무엇을 캐시하고 언제 버릴지"의 판단이 중심입니다.

## 핵심 개념 1: 서버 상태와 클라이언트 상태

상태를 소유자와 수명으로 나눕니다.

| 구분 | 예 | 소유자 | 도구 |
|---|---|---|---|
| 서버 상태 | 주문 목록, 사용자 정보 | 서버 | TanStack Query·SWR |
| URL 상태 | 검색어, 페이지, 필터 | URL | 라우터·searchParams |
| 전역 UI 상태 | 장바구니, 테마, 알림 | 클라이언트 | Zustand·Context |
| 지역 UI 상태 | 입력값, 모달 열림 | 컴포넌트 | useState |

```mermaid
flowchart LR
    A["서버 상태<br/>캐시·재검증"] --> B["Query 캐시"]
    C["클라이언트 상태<br/>즉시 변경"] --> D["Zustand·Context"]
    B --> E["화면"]
    D --> E
    F["URL 상태"] --> E
    G["지역 상태"] --> E
```

**URL에 둘 수 있는 상태는 URL에 둡니다.** 검색어·페이지·정렬은 새로고침과 공유가 가능해야 합니다. `useState`에만 두면 링크를 공유했을 때 같은 화면이 나오지 않습니다.

**서버 상태를 클라이언트 상태로 복사하지 않습니다.** 복사하는 순간 두 개의 진실이 생깁니다. 서버 상태는 캐시에서 직접 읽고, 파생 값은 셀렉터로 계산하세요.

## 핵심 개념 2: Query의 캐시 모델

TanStack Query는 `queryKey`로 캐시를 식별합니다. 키가 같으면 같은 데이터로 취급합니다.

```ts
const orderKeys = {
  all: ["orders"] as const,
  list: (status: string) => [...orderKeys.all, "list", status] as const,
  detail: (id: string) => [...orderKeys.all, "detail", id] as const,
};
```

배열의 앞부분을 넓은 범위로 두면 부분 무효화가 쉬워집니다. `["orders"]`로 무효화하면 목록·상세가 모두 무효가 됩니다.

| 옵션 | 의미 | 기본 감각 |
|---|---|---|
| `staleTime` | 이 시간 동안 데이터를 신선하다고 간주 | 목록 30초, 상세 5분 |
| `gcTime` | 사용되지 않는 캐시를 메모리에 유지 | 5~30분 |
| `retry` | 실패 시 재시도 횟수 | 조회 2회, 변경 0회 |
| `refetchOnWindowFocus` | 창 포커스 시 재검증 | 대시보드 true |
| `enabled` | 조건부 실행 | id 있을 때만 |

`staleTime`은 "캐시를 언제까지 믿을지"이고, `gcTime`은 "안 쓰는 캐시를 언제 지울지"입니다. 둘을 혼동하면 메모리나 신선도 문제가 생깁니다.

```ts
const client = new QueryClient();
const orders = await client.fetchQuery({
  queryKey: orderKeys.list("paid"),
  queryFn: () => loadOrders("paid"),
  staleTime: 30_000,
});
```

같은 키로 다시 `fetchQuery`를 호출하면, `staleTime` 안에서는 네트워크를 타지 않고 캐시를 돌려줍니다.

### 무효화와 재검증

변경(mutation) 후에는 관련 캐시를 무효화합니다.

```ts
await client.invalidateQueries({ queryKey: orderKeys.all });
```

무효화는 "이 데이터는 낡았다"고 표시하고, 활성 구독이 있으면 백그라운드에서 다시 가져옵니다. 즉시 기다려야 하면 `refetchQueries`를 씁니다.

```ts
await client.refetchQueries({ queryKey: orderKeys.detail(orderId) });
```

무효화 범위를 너무 넓게 잡으면 불필요한 요청이 쏟아집니다. `["orders"]` 전체가 아니라 `["orders", "detail", id]`만 무효화할 수 있는지 먼저 판단하세요. 다만 목록의 합계·정렬이 바뀌는 변경이라면 목록도 함께 무효화해야 합니다.

## 핵심 개념 3: 낙관적 업데이트와 롤백

사용자가 "저장"을 누른 뒤 서버 응답을 기다리면 UI가 굼떠 보입니다. 낙관적 업데이트는 먼저 화면을 바꾸고, 실패하면 되돌립니다.

```ts
const key = orderKeys.detail(orderId);
await client.cancelQueries({ queryKey: key });
const previous = client.getQueryData<Order>(key);

client.setQueryData<Order>(key, (old) => (old ? { ...old, amount: nextAmount } : old));

try {
  await updateOrder(orderId, nextAmount);
} catch (error) {
  client.setQueryData(key, previous);   // 롤백
  throw error;
} finally {
  await client.invalidateQueries({ queryKey: key });
}
```

순서가 중요합니다.

1. 진행 중인 요청을 취소해 낙관적 값이 덮어쓰이지 않게 합니다.
2. 이전 값을 스냅샷으로 저장합니다.
3. 캐시를 즉시 갱신합니다.
4. 성공하면 서버 응답으로 확정하거나 무효화합니다.
5. 실패하면 스냅샷으로 되돌립니다.

```mermaid
sequenceDiagram
    participant U as 사용자
    participant C as Query 캐시
    participant S as 서버
    U->>C: 변경 요청
    C->>C: 이전 값 스냅샷
    C->>C: 낙관적 값 적용
    C->>S: PATCH /orders/A-1
    alt 성공
        S-->>C: 새 값
        C->>C: 캐시 확정·무효화
    else 실패
        S-->>C: 오류
        C->>C: 스냅샷 롤백
    end
```

낙관적 업데이트는 **되돌릴 수 있는 변경**에만 씁니다. 결제·재고 차감처럼 서버가 최종 결정을 내리는 작업은 "처리 중" 상태를 보여 주고 응답 후 확정하는 편이 안전합니다.

## 핵심 개념 4: Zustand로 클라이언트 상태 관리

Zustand는 스토어를 값으로 만들고, 컴포넌트는 필요한 부분만 구독합니다.

```ts
import { create } from "zustand";

type CartStore = {
  items: CartItem[];
  add: (item: Omit<CartItem, "quantity">) => void;
  clear: () => void;
};

export const useCart = create<CartStore>()((set) => ({
  items: [],
  add: (item) =>
    set((state) => ({ items: [...state.items, { ...item, quantity: 1 }] })),
  clear: () => set({ items: [] }),
}));
```

React 밖에서도 같은 스토어를 쓸 수 있습니다. `zustand/vanilla`의 `createStore`는 테스트·SSR·비React 코드에서 유용합니다.

```ts
const cart = createStore<CartState>()((set) => ({ /* ... */ }));
cart.getState().add(item);
const unsubscribe = cart.subscribe((state) => console.log(state.items.length));
unsubscribe();
```

### 파생 상태는 셀렉터로

합계·개수처럼 계산 가능한 값은 상태에 저장하지 않습니다.

```ts
const selectTotal = (state: CartState) =>
  state.items.reduce((sum, item) => sum + item.price * item.quantity, 0);

const total = useCart(selectTotal);
```

Zustand의 기본 비교는 `Object.is`입니다. 셀렉터가 매번 새 객체를 반환하면 불필요한 렌더가 발생합니다.

```ts
// 매 렌더마다 새 객체 → 구독이 계속 깨짐
const summary = useCart((state) => ({ count: state.items.length, total: selectTotal(state) }));

// 원시값을 각각 구독
const count = useCart((state) => state.items.length);
const total = useCart(selectTotal);
```

객체가 꼭 필요하면 `useShallow`를 쓰거나, 스토어 밖에서 `useMemo`로 조합하세요.

### Context vs Zustand

| 기준 | Context | Zustand |
|---|---|---|
| 용도 | 테마·로케일·의존성 주입 | 자주 바뀌는 전역 UI 상태 |
| 변경 빈도 | 낮음 | 높음 |
| 구독 단위 | Provider 하위 전체 | 셀렉터 단위 |
| 설정 | 추가 라이브러리 없음 | 작은 라이브러리 |

Context는 값이 바뀌면 하위 소비자가 모두 리렌더됩니다. 테마처럼 드물게 바뀌는 값에 적합합니다. 장바구니·필터처럼 자주 바뀌면 Zustand가 유리합니다.

## 핵심 개념 5: 로딩·에러·빈 상태

캐시 상태를 UI로 매핑하는 규칙을 정합니다.

```tsx
function OrderList({ status }: { status: string }) {
  const { data, isPending, isError, error, refetch } = useQuery({
    queryKey: orderKeys.list(status),
    queryFn: () => loadOrders(status),
  });

  if (isPending) return <p role="status">불러오는 중…</p>;
  if (isError) {
    return (
      <div role="alert">
        <p>{error.message}</p>
        <button type="button" onClick={() => void refetch()}>다시 시도</button>
      </div>
    );
  }
  if (data.length === 0) return <p role="status">주문이 없습니다</p>;
  return <ul>{data.map((order) => <li key={order.id}>{order.id}</li>)}</ul>;
}
```

`isPending`과 `isFetching`을 구분하세요. `isPending`은 캐시에 데이터가 없어 처음 기다리는 상태이고, `isFetching`은 백그라운드 재검증을 포함합니다. 재검증 중에도 이전 데이터를 보여 주면 화면이 깜빡이지 않습니다.

```tsx
{isFetching && !isPending ? <span aria-hidden>갱신 중…</span> : null}
```

에러 UI에는 **재시도 경로**를 둡니다. 네트워크 오류는 일시적일 수 있습니다. 반면 401·403은 재시도보다 로그인·권한 안내가 맞습니다. 상태 코드에 따라 분기하세요.

빈 상태는 "데이터가 없음"과 "필터 결과가 없음"을 구분합니다. 후자는 필터 초기화 버튼을 제공합니다.

### 뮤테이션 상태

조회와 달리 생성·수정·삭제는 성공·실패를 사용자에게 분명히 알려야 합니다. 뮤테이션에도 `isPending`·`isError`가 있지만, 폼 제출과 결합할 때는 결과를 지역 상태로 두는 편이 단순할 때가 많습니다.

```ts
const mutation = useMutation({
  mutationFn: (input: UpdateOrderInput) => updateOrder(input),
  onSuccess: (order) => {
    queryClient.setQueryData(orderKeys.detail(order.id), order);
    void queryClient.invalidateQueries({ queryKey: orderKeys.list("paid") });
  },
});
```

성공 시 상세 캐시를 서버 응답으로 확정하고 목록은 무효화합니다. 실패 시에는 `mutation.error`를 폼 근처에 표시하고, 입력값은 유지해 다시 시도할 수 있게 합니다. 성공 후 폼을 닫거나 목록으로 이동하는 것은 **성공 콜백에서** 처리해, 실패한 입력을 잃지 않게 합니다.

조회 캐시와 뮤테이션 상태를 같은 컴포넌트에서 다룰 때는 역할을 분리하세요. 캐시는 "서버의 현재 값", 뮤테이션 상태는 "이번 시도의 진행·결과"입니다.

## 핵심 개념 6: 캐시 키와 SSR

캐시 키는 **직렬화 가능한 값**이어야 합니다. 객체를 그대로 넣으면 참조가 달라질 때 다른 키로 취급됩니다.

```ts
// 나쁜 예: 매번 새 객체
useQuery({ queryKey: ["orders", { status, page }], queryFn: ... });

// 좋은 예: 원시값을 순서대로
useQuery({ queryKey: ["orders", "list", status, page], queryFn: ... });
```

키에 포함해야 하는 값은 **요청 결과를 바꾸는 모든 입력**입니다. 사용자 ID·테넌트·로케일·필터·페이지. 빼먹으면 다른 사용자의 데이터를 캐시에서 보게 되는 보안 사고로 이어질 수 있습니다.

SSR에서는 서버에서 만든 캐시를 클라이언트로 넘깁니다. TanStack Query는 `dehydrate`/`hydrate`를 제공합니다.

```ts
// 서버
const dehydrated = dehydrate(queryClient);

// 클라이언트
const queryClient = new QueryClient();
hydrate(queryClient, dehydrated);
```

주의할 점은 **사용자별 데이터**입니다. 공용 CDN 캐시에 개인 데이터를 넣으면 안 됩니다. `Cache-Control: private`과 사용자별 키를 사용하세요.

## 실무에서는

**서버 상태를 useState에 복사하지 않기.** 복사본은 낡고, 동기화 코드가 늘어납니다. 캐시를 직접 읽고 파생 값은 계산하세요.

**뮤테이션 후 무효화를 빠뜨리지 않기.** 생성·수정·삭제 후 관련 키를 무효화합니다. 목록·상세·대시보드 합계가 서로 다른 키라면 함께 처리하세요.

**에러 경계와 재시도.** Query의 재시도는 지수 백오프를 기본으로 합니다. 4xx는 재시도하지 않도록 조건을 둡니다.

**캐시 키 팩토리.** 문자열을 손으로 조합하지 말고 `orderKeys.list(status)`처럼 한 곳에서 만듭니다. 오타와 불일치를 줄입니다.

**전역 상태 최소화.** 정말 여러 화면이 공유하는 UI 상태만 전역으로 둡니다. 나머지는 지역 상태나 URL로 충분합니다.

**테스트.** Query는 `QueryClient`를 주입해 테스트합니다. `retry: false`, `gcTime: 0`으로 결정적으로 만들고, `fetchQuery` 결과와 호출 횟수를 검증하세요. Zustand는 `createStore`로 React 없이 테스트합니다.

**DevTools.** TanStack Query DevTools로 캐시 키·신선도·재검증을 눈으로 확인합니다. Zustand DevTools는 액션 이름을 붙이면 변경 추적이 쉬워집니다.

▶ 오른쪽 IDE의 `examples/01_zustand.ts` 를 실행해 보세요. 장바구니 액션, 셀렉터, 구독 해제를 확인합니다. 이어서 `examples/02_query_core.ts` 에서 staleTime·무효화·낙관적 값·롤백을, `examples/03_cache_policy.ts` 에서 TTL·태그 무효화·stale-while-revalidate를 확인하세요.

## 정리

- 서버 상태와 클라이언트 상태를 구분하고, 서버 상태는 Query 캐시에 둡니다.
- URL에 둘 수 있는 상태(검색·페이지·필터)는 URL에 둡니다.
- `queryKey`는 계층적으로 설계하고, 결과를 바꾸는 모든 입력을 포함합니다.
- `staleTime`은 신선도, `gcTime`은 메모리 유지 기간입니다.
- 변경 후 관련 키를 무효화하고, 필요하면 낙관적 업데이트와 롤백을 사용합니다.
- Zustand는 자주 바뀌는 전역 UI 상태에, Context는 드물게 바뀌는 값에 적합합니다.
- 파생 상태는 셀렉터로 계산하고, 새 객체 반환으로 인한 불필요한 렌더를 피합니다.
- 로딩·에러·빈 상태를 구분하고 재시도·필터 초기화 경로를 제공합니다.
- SSR 캐시는 직렬화해 넘기되 사용자별 데이터와 공용 캐시를 분리합니다.

실습 과제(`exercise.ts`)에서는 Zustand 장바구니 스토어와 Query 기반 주문 API를 구현합니다. 불변 업데이트, 셀렉터 합계, 구독 알림, staleTime 캐시 재사용, 무효화 후 재조회를 채점합니다.

## 다음 강의 예고

캐시와 상태를 서버로 끌어올리면 네트워크 왕복과 초기 로딩을 줄일 수 있습니다. [Next.js App Router](/courses/typescript/07-frontend/04-nextjs)에서는 서버 컴포넌트, 서버 액션, `use cache`·`cacheLife`·태그 무효화, 스트리밍과 라우팅을 다룹니다.

## 더 읽을거리

- [TanStack Query 문서](https://tanstack.com/query/latest)
- [TanStack Query — Caching](https://tanstack.com/query/latest/docs/framework/react/guides/caching)
- [TanStack Query — Optimistic Updates](https://tanstack.com/query/latest/docs/framework/react/guides/optimistic-updates)
- [Zustand 문서](https://zustand.docs.pmnd.rs/)
- [React — Managing State](https://react.dev/learn/managing-state)
- [Next.js — Caching](https://nextjs.org/docs/app/getting-started/caching)
