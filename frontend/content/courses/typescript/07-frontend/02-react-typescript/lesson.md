---
title: "React + TypeScript"
summary: "컴포넌트 props와 children, 판별 유니온 props, 제네릭 컴포넌트를 타입으로 설계합니다. useState·useReducer·useRef·useEffect와 이벤트·Context의 타입을 익히고, 서버 렌더링으로 결과를 검증합니다."
duration: 60
level: 중급
tags: [typescript, react, components, hooks, props, ssr]
requiresKey: false
objectives:
  - "props·children·선택 속성을 타입으로 표현하고 잘못된 사용을 컴파일에서 막을 수 있다"
  - "판별 유니온 props로 불가능한 조합을 표현 불가능하게 만들 수 있다"
  - "제네릭 컴포넌트에서 입력 타입이 렌더 함수와 key 함수로 이어지게 설계할 수 있다"
  - "useState·useReducer·useRef·useEffect와 이벤트 핸들러의 타입을 상황에 맞게 작성할 수 있다"
  - "renderToStaticMarkup으로 컴포넌트 결과를 검증하고 SSR에서 실행되지 않는 코드를 구분할 수 있다"
---

## 왜 필요한가요?

React 컴포넌트는 함수입니다. 입력은 props, 출력은 화면입니다. TypeScript를 쓰면 이 입력과 출력을 타입으로 고정해, 런타임 전에 잘못된 사용을 잡을 수 있습니다.

```tsx
// 타입이 없으면 오타와 누락이 런타임까지 간다.
function Price({ amount, currency }) {
  return <span>{amount.toLocaleString()} {currency}</span>;
}

<Price amout={1000} />   // 오타: amount 가 undefined → 런타임 오류
```

타입을 붙이면 `amout`는 컴파일 오류가 되고, 필수 prop 누락도 바로 드러납니다. 하지만 `any`를 쓰거나 `React.FC`에 의존하면 이 장점이 사라집니다. 또한 props가 많아질수록 "이 조합은 허용되면 안 된다"는 규칙을 표현해야 합니다. 예를 들어 로딩 중에는 `data`가 없고, 성공 시에는 `error`가 없어야 합니다.

이번 강의는 컴포넌트를 **작게, 그러나 정확하게** 타입으로 설계하는 방법을 다룹니다. hooks와 이벤트, Context까지 포함해 실제 화면 코드에서 마주치는 타입 문제를 정리합니다.

## 핵심 개념 1: props와 children

가장 기본은 객체 타입입니다.

```tsx
type CardProps = {
  title: string;
  subtitle?: string;
  children?: React.ReactNode;
};

function Card({ title, subtitle, children }: CardProps) {
  return (
    <article>
      <h2>{title}</h2>
      {subtitle ? <p>{subtitle}</p> : null}
      {children}
    </article>
  );
}
```

`children`은 `ReactNode`로 받습니다. `ReactNode`는 문자열·숫자·JSX·배열·`null`·`undefined`를 모두 포함합니다. `JSX.Element`로 좁히면 문자열 children을 받을 수 없습니다.

```tsx
// children 을 문자열로만 제한하고 싶다면
type BadgeProps = { children: string };
```

`React.FC`는 암묵적으로 `children`을 포함하고, 반환 타입을 고정합니다. 최근에는 일반 함수에 props 타입을 붙이는 방식이 권장됩니다. `React.FC`가 나쁜 것은 아니지만, `children`이 없는 컴포넌트에도 children을 허용하는 실수를 만들 수 있습니다.

```tsx
// 권장
function Button({ label }: { label: string }) { /* ... */ }

// children 이 없는 컴포넌트에 children 을 허용
const Button: React.FC<{ label: string }> = ({ label }) => <button>{label}</button>;
```

선택 속성은 `?`로 표시하고, 기본값은 구조 분해에서 줍니다.

```tsx
function Badge({ tone = "neutral", children }: { tone?: "neutral" | "success"; children: React.ReactNode }) {
  return <span data-tone={tone}>{children}</span>;
}
```

`tone?: "neutral" | "success"`는 `undefined`를 허용합니다. 기본값을 주면 내부에서는 `"neutral" | "success"`로 좁혀집니다.

### HTML 속성 확장

기존 HTML 요소의 속성을 그대로 받고 싶으면 `ComponentProps`를 사용합니다.

```tsx
type ButtonProps = React.ComponentPropsWithoutRef<"button"> & {
  variant?: "primary" | "ghost";
};

function Button({ variant = "primary", ...rest }: ButtonProps) {
  return <button data-variant={variant} {...rest} />;
}
```

`onClick`·`disabled`·`type` 같은 속성이 자동으로 포함되고, `ref`는 제외됩니다(`WithoutRef`). `ref`가 필요하면 `ComponentPropsWithRef`를 씁니다.

## 핵심 개념 2: 판별 유니온 props

상태에 따라 props가 달라지는 컴포넌트는 판별 유니온으로 표현합니다.

```tsx
type AsyncStateProps<T> =
  | { status: "loading" }
  | { status: "error"; error: Error; retry: () => void }
  | { status: "success"; data: T };
```

```tsx
function OrderSummary(props: AsyncStateProps<Order>) {
  switch (props.status) {
    case "loading":
      return <p role="status">불러오는 중…</p>;
    case "error":
      return (
        <div role="alert">
          <p>{props.error.message}</p>
          <button type="button" onClick={props.retry}>다시 시도</button>
        </div>
      );
    case "success":
      return <p>{props.data.amount.toLocaleString("ko-KR")}원</p>;
    default: {
      const exhaustive: never = props;
      return exhaustive;
    }
  }
}
```

`success` 상태에서는 `error`에 접근할 수 없고, `loading`에서는 `data`가 없습니다. **불가능한 조합을 타입으로 표현 불가능하게** 만드는 것이 핵심입니다.

```tsx
// 컴파일 오류: success 에는 error 가 없다
<OrderSummary status="success" data={order} error={new Error("x")} />
```

이 패턴은 API 응답·폼 제출 상태·권한별 UI에 모두 적용됩니다. `status` 같은 판별 필드를 두고, `switch`에서 모든 경우를 처리하면 새 상태 추가 시 `never` 검사가 알려 줍니다.

## 핵심 개념 3: 제네릭 컴포넌트

목록·표·셀렉트처럼 데이터 모양이 다양한 컴포넌트는 제네릭으로 씁니다.

```tsx
type ListProps<T> = {
  items: T[];
  keyOf: (item: T) => string;
  renderItem: (item: T) => React.ReactNode;
  empty?: React.ReactNode;
};

function List<T>({ items, keyOf, renderItem, empty }: ListProps<T>) {
  if (items.length === 0) return <>{empty ?? "항목이 없습니다"}</>;
  return (
    <ul>
      {items.map((item) => <li key={keyOf(item)}>{renderItem(item)}</li>)}
    </ul>
  );
}
```

사용할 때 `T`는 `items`에서 추론됩니다. `renderItem`의 매개변수도 같은 타입으로 좁혀지므로, `order.amout` 같은 오타가 컴파일에서 잡힙니다.

```tsx
<List
  items={orders}
  keyOf={(order) => order.id}
  renderItem={(order) => `${order.id} · ${order.amount}원`}
/>
```

제네릭 컴포넌트에서 흔한 실수는 타입 매개변수를 너무 많이 두는 것입니다. `T`, `K`, `V`가 얽히면 호출부에서 추론이 어려워집니다. 정말 필요한 하나나 둘로 줄이고, 나머지는 파생 타입으로 계산하세요.

```tsx
// key 를 별도 타입 매개변수로 받지 않고 keyOf 로 캡슐화
type TableProps<T> = {
  rows: T[];
  keyOf: (row: T) => string;
  columns: Array<{ header: string; render: (row: T) => React.ReactNode }>;
};
```

## 핵심 개념 4: hooks의 타입

### useState

초기값에서 타입이 추론됩니다. `null`로 시작하면 제네릭을 명시합니다.

```tsx
const [count, setCount] = useState(0);                  // number
const [selectedId, setSelectedId] = useState<string | null>(null);
const [items, setItems] = useState<Order[]>([]);
```

`useState<Order[]>([])`에서 빈 배열은 `never[]`로 추론될 수 있으므로 제네릭이 필요합니다. 함수형 업데이트는 이전 상태를 안전하게 사용합니다.

```tsx
setItems((prev) => [...prev, order]);
```

### useReducer

복잡한 상태 전이는 reducer로 분리합니다. 액션을 판별 유니온으로 정의하고, `switch`의 `default`에서 `never` 검사를 둡니다.

```tsx
type Action =
  | { type: "add"; item: Omit<CartItem, "quantity"> }
  | { type: "remove"; sku: string }
  | { type: "clear" };

function reducer(state: CartState, action: Action): CartState {
  switch (action.type) {
    case "add": /* ... */
    case "remove": /* ... */
    case "clear": return { items: [] };
    default: {
      const exhaustive: never = action;
      return exhaustive;
    }
  }
}

const [state, dispatch] = useReducer(reducer, { items: [] });
```

reducer는 컴포넌트 밖의 순수 함수이므로, DOM 없이 테스트할 수 있습니다. 06-04에서 배운 단위 테스트가 그대로 적용됩니다.

### useRef

DOM 참조는 `useRef<HTMLInputElement>(null)`로 시작하고, `.current`는 `HTMLInputElement | null`입니다.

```tsx
const inputRef = useRef<HTMLInputElement>(null);
useEffect(() => {
  inputRef.current?.focus();
}, []);
```

`useRef<number>(0)`처럼 변경 가능한 값을 담을 수도 있습니다. 렌더 중에 `.current`를 읽고 쓰면 예측이 어려워지므로, effect·이벤트 핸들러에서 사용하세요.

### useEffect

effect의 반환값은 정리 함수이거나 `undefined`입니다. `async` 함수를 직접 넘길 수 없습니다.

```tsx
// 잘못된 예: Promise 를 반환
useEffect(async () => { await load(); }, []);

// 올바른 예: 내부에 async 함수 정의
useEffect(() => {
  let cancelled = false;
  void (async () => {
    const data = await load();
    if (!cancelled) setData(data);
  })();
  return () => { cancelled = true; };
}, []);
```

의존성 배열에는 effect가 읽는 값을 모두 넣습니다. `react-hooks/exhaustive-deps` 린트 규칙이 이를 검사합니다. 빈 배열은 "마운트 시 한 번"이지만, StrictMode 개발 모드에서는 effect가 두 번 실행될 수 있으므로 정리 함수가 멱등해야 합니다.

## 핵심 개념 5: 이벤트와 Context

이벤트 핸들러는 `ChangeEvent`·`FormEvent`·`MouseEvent` 같은 제네릭 타입을 씁니다.

```tsx
function TextField({ onChange }: { onChange: (value: string) => void }) {
  return (
    <input
      onChange={(event: React.ChangeEvent<HTMLInputElement>) => {
        onChange(event.currentTarget.value);
      }}
    />
  );
}
```

`event.target`은 이벤트가 발생한 요소이고, `currentTarget`은 핸들러가 붙은 요소입니다. input의 `onChange`에서는 둘이 같지만, 위임 구조에서는 다릅니다. 타입도 `target`이 `EventTarget`이라 좁히기가 필요합니다. 핸들러 안에서는 `currentTarget`이 더 정확합니다.

폼 제출은 `FormEvent<HTMLFormElement>`를 받고 `preventDefault()`를 호출합니다.

```tsx
function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  const email = String(data.get("email") ?? "");
}
```

Context는 기본값과 타입을 함께 정합니다. `null` 기본값 + 커스텀 훅으로 Provider 누락을 잡는 패턴이 안전합니다.

```tsx
const ThemeContext = createContext<Theme | null>(null);

function useTheme(): Theme {
  const theme = useContext(ThemeContext);
  if (!theme) throw new Error("ThemeProvider 안에서만 사용할 수 있습니다");
  return theme;
}
```

`createContext<Theme>(undefined as unknown as Theme)` 같은 단언은 피하세요. 런타임 오류를 타입 시스템이 숨깁니다.

## 핵심 개념 6: 렌더링과 검증

React 컴포넌트는 서버에서 문자열로 렌더링할 수 있습니다.

```tsx
import { renderToStaticMarkup } from "react-dom/server";

const html = renderToStaticMarkup(<OrderSummary status="success" data={order} />);
assert.match(html, /36,000원/);
```

서버 렌더링에서는 `useState`·`useReducer`의 **초기 렌더**가 실행되지만, `useEffect`는 실행되지 않습니다. `window`·`document` 접근은 실패합니다. 이 차이를 이용하면 컴포넌트의 순수 렌더 결과를 테스트할 수 있습니다.

```mermaid
flowchart LR
    A["props"] --> B["컴포넌트 함수"]
    B --> C["React Element"]
    C --> D["renderToStaticMarkup<br/>또는 브라우저 reconciler"]
    D --> E["HTML"]
    B --> F["hooks 상태"]
    F --> B
```

렌더는 **순수**해야 합니다. 렌더 중에 `Math.random()`·`Date.now()`를 쓰면 서버와 클라이언트 결과가 달라지고, 같은 props에도 다른 HTML이 나옵니다. 이런 값은 상태나 effect로 옮기세요.

컴포넌트 테스트는 다음 순서로 씁니다.

| 수준 | 도구 | 검증 |
|---|---|---|
| 순수 함수 | `node:test` | reducer·selector·포맷 |
| 정적 렌더 | `renderToStaticMarkup` | HTML·접근성 속성 |
| 상호작용 | 브라우저 자동화·Testing Library | 클릭·입력·포커스 |
| E2E | Playwright | 사용자 흐름 |

## 실무에서는

**props는 작게, 도메인 타입은 공유.** `Order` 타입을 컴포넌트마다 복제하지 말고 한 곳에서 정의합니다. API 타입과 UI 타입이 다르면 매핑 함수를 둡니다.

**`any` 대신 `unknown`.** 외부 데이터를 컴포넌트로 넘기기 전에 검증하세요. `as Order`는 경계에서 위험합니다.

**key는 안정적인 ID.** 배열 인덱스를 key로 쓰면 삭제·정렬 시 상태가 엉뚱한 항목에 붙습니다.

**상태를 최소화.** 파생 가능한 값은 렌더에서 계산합니다. `total`을 별도 상태로 두면 동기화 버그가 생깁니다.

**메모이제이션은 측정 후.** `memo`·`useMemo`·`useCallback`은 비용이 있습니다. 프로파일러로 병목을 확인한 뒤 적용하세요.

**서버/클라이언트 경계.** Next.js App Router에서는 서버 컴포넌트가 기본입니다. `useState`·`useEffect`가 필요한 곳에만 `"use client"`를 붙입니다. 이 내용은 07-04에서 자세히 다룹니다.

**접근성 속성은 props 설계에 포함.** `aria-invalid`·`aria-describedby`·`role`을 컴포넌트가 책임지면 사용처에서 빠뜨리기 어렵습니다.

▶ 오른쪽 IDE의 `examples/01_props.tsx` 를 실행해 보세요. 기본 props, 판별 유니온 Alert, 제네릭 List와 서버 렌더 HTML을 확인합니다. 이어서 `examples/02_hooks.tsx` 에서 useReducer·useState·useRef·useEffect의 타입을, `examples/03_events_forms.tsx` 에서 이벤트·폼·Context 타입과 접근성 속성을 확인하세요.

## 정리

- 컴포넌트 props는 객체 타입으로 정의하고, children은 `ReactNode`로 받습니다.
- 선택 속성은 `?`와 기본값으로 처리하고, HTML 속성은 `ComponentProps`로 확장합니다.
- 판별 유니온 props로 상태별로 허용되는 필드를 제한하고 `never` 검사로 누락을 막습니다.
- 제네릭 컴포넌트는 입력 타입이 key·render 함수로 이어지게 설계합니다.
- `useState`는 빈 배열·null에서 제네릭이 필요하고, `useReducer`는 액션을 판별 유니온으로 정의합니다.
- `useRef<HTMLInputElement>(null)`의 current는 null 가능이며 effect에서 접근합니다.
- 이벤트는 `ChangeEvent`·`FormEvent`로 타입을 붙이고 `currentTarget`을 사용합니다.
- Context는 null 기본값 + 커스텀 훅으로 Provider 누락을 잡습니다.
- `renderToStaticMarkup`으로 정적 렌더를 검증하고, effect·브라우저 API는 서버에서 실행되지 않음을 기억합니다.

실습 과제(`exercise.tsx`)에서는 장바구니 reducer와 제네릭 `DataTable`을 구현합니다. 불변 업데이트, 수량 0 삭제, 합계, 표의 caption·scope·정렬 속성, 빈 상태의 `role="status"`를 채점합니다.

## 다음 강의 예고

컴포넌트가 늘어나면 "이 데이터는 어디에 둘 것인가"가 문제가 됩니다. [상태 관리와 데이터 패칭](/courses/typescript/07-frontend/03-state-data-fetching)에서는 서버 상태와 클라이언트 상태를 구분하고, TanStack Query의 캐시·무효화와 Zustand의 전역 상태를 비교합니다.

## 더 읽을거리

- [React — TypeScript](https://react.dev/learn/typescript)
- [React — Passing Props to a Component](https://react.dev/learn/passing-props-to-a-component)
- [React — Extracting State Logic into a Reducer](https://react.dev/learn/extracting-state-logic-into-a-reducer)
- [React — Synchronizing with Effects](https://react.dev/learn/synchronizing-with-effects)
- [TypeScript — JSX](https://www.typescriptlang.org/docs/handbook/jsx.html)
