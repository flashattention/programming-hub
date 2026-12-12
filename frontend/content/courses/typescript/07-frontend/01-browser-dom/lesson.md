---
title: "브라우저와 DOM"
summary: "브라우저가 HTML을 화면으로 바꾸는 과정과 DOM 이벤트 모델을 이해합니다. 이벤트 위임·AbortSignal 정리, fetch와 웹 표준 API의 타입, 레이아웃 스래싱을 피하는 읽기·쓰기 배치까지 실무 프론트엔드의 기반을 다룹니다."
duration: 55
level: 중급
tags: [typescript, dom, browser, events, fetch, rendering]
requiresKey: false
objectives:
  - "HTML 파싱부터 Composite까지 브라우저 렌더링 파이프라인을 설명할 수 있다"
  - "이벤트 캡처·버블·위임을 이해하고 리스너를 AbortSignal로 안전하게 정리할 수 있다"
  - "fetch·Response·URL·Headers의 타입을 활용해 경계에서 응답을 검증할 수 있다"
  - "DOM 읽기와 쓰기를 배치해 레이아웃 스래싱을 줄일 수 있다"
  - "DOM 직접 조작과 프레임워크 렌더링의 차이를 이해하고 SSR·hydration을 고려할 수 있다"
---

## 왜 필요한가요?

React나 Next.js를 쓰면 DOM을 직접 만질 일이 줄어듭니다. 하지만 브라우저가 언제 다시 그리는지, 이벤트가 어떤 순서로 전파되는지, `fetch` 응답이 정말 기대한 모양인지 아는 것은 프레임워크와 무관합니다. 이 지식이 없으면 "스크롤이 버벅여요", "모달 바깥을 눌렀는데 닫혀요", "가끔 흰 화면이 떠요" 같은 문제를 추측으로 고치게 됩니다.

```ts
// 흔한 레이아웃 스래싱: 읽기와 쓰기를 번갈아 합니다.
for (const card of cards) {
  const width = card.offsetWidth;      // 레이아웃 강제
  card.style.width = `${width + 10}px`; // 스타일 변경 → 다음 읽기에서 다시 레이아웃
}
```

이 코드는 카드 100개에 대해 레이아웃을 100번 계산할 수 있습니다. 읽기를 모두 모은 뒤 쓰기를 하면 한 번으로 줄어듭니다. DOM API를 몰라도 React 코드에서 같은 실수가 반복됩니다.

이번 강의는 브라우저의 동작 원리를 **타입과 측정** 중심으로 정리합니다. Node에서도 사용할 수 있는 `EventTarget`·`Response`·`URL`로 실습하되, 개념은 브라우저에 그대로 적용됩니다.

## 핵심 개념 1: 렌더링 파이프라인

브라우저는 HTML을 받으면 다음 단계를 거칩니다.

```mermaid
flowchart LR
    A["HTML"] --> B["DOM"]
    C["CSS"] --> D["CSSOM"]
    B --> E["Render Tree"]
    D --> E
    E --> F["Layout<br/>위치·크기"]
    F --> G["Paint<br/>픽셀"]
    G --> H["Composite<br/>레이어 합성"]
    H --> I["화면"]
```

- **DOM**: HTML을 파싱한 트리. JavaScript가 조작하는 객체 모델입니다.
- **CSSOM**: 스타일시트를 파싱한 규칙 트리.
- **Render Tree**: 화면에 보이는 요소만 결합합니다. `display: none`은 제외됩니다.
- **Layout(Reflow)**: 각 요소의 위치와 크기를 계산합니다.
- **Paint**: 색·테두리·텍스트를 그립니다.
- **Composite**: 레이어를 합성해 화면에 출력합니다.

JavaScript 실행도 이 흐름을 막습니다. `<script>`가 파서를 차단하면 DOM 구성이 멈춥니다. 그래서 `defer`·`async`·모듈 스크립트를 사용합니다.

```html
<script type="module" src="/app.js"></script>
```

`type="module"`은 기본적으로 지연 실행되고, 엄격 모드로 동작합니다.

### 리플로우와 리페인트

`width`·`height`·`margin`·`font-size`를 바꾸면 Layout이 다시 필요합니다. `color`·`background`만 바꾸면 Paint부터 다시 합니다. `transform`·`opacity`는 Composite 단계에서 처리되어 상대적으로 저렴합니다.

```ts
// Layout 을 유발
element.style.width = "200px";

// Composite 중심
element.style.transform = "translateX(20px)";
element.style.opacity = "0.8";
```

애니메이션은 `requestAnimationFrame`과 `transform`·`opacity`를 우선 사용하세요. `setInterval`로 스타일을 바꾸면 프레임과 어긋나 떨림이 생깁니다.

### 레이아웃 스래싱

`offsetWidth`·`getBoundingClientRect`·`scrollTop` 같은 읽기는 브라우저가 최신 레이아웃을 보장하기 위해 **강제 동기 레이아웃**을 일으킬 수 있습니다. 읽기와 쓰기를 번갈아 하면 매번 재계산됩니다.

```ts
// 나쁜 예: 읽기 → 쓰기 → 읽기 → 쓰기
for (const card of cards) {
  const width = card.offsetWidth;
  card.style.width = `${width + 10}px`;
}

// 좋은 예: 읽기를 모두 모은 뒤 쓰기
const widths = cards.map((card) => card.offsetWidth);
cards.forEach((card, index) => {
  card.style.width = `${widths[index]! + 10}px`;
});
```

React에서도 `useLayoutEffect`에서 측정하고 같은 effect에서 상태를 바꾸면 추가 렌더링이 발생합니다. 측정값은 `ref`에 모으고, 쓰기는 `requestAnimationFrame`으로 미루세요.

## 핵심 개념 2: DOM 타입

TypeScript의 `lib.dom.d.ts`는 DOM API의 타입을 제공합니다. `document.querySelector`는 `Element | null`을 돌려주므로, 사용 전에 null 검사가 필요합니다.

```ts
const input = document.querySelector<HTMLInputElement>("#email");
if (!input) throw new Error("#email 이 없습니다");
input.value = "";
```

`querySelector`의 제네릭은 **단언**에 가깝습니다. 실제 DOM이 `HTMLInputElement`가 아니면 런타임에 프로퍼티가 없을 수 있습니다. 선택자와 제네릭을 맞게 쓰고, 가능하면 `instanceof`로 확인하세요.

```ts
const element = document.querySelector("#email");
if (element instanceof HTMLInputElement) {
  element.value = "";
}
```

`document.getElementById`는 `HTMLElement | null`을 돌려주고, `querySelector`는 `Element | null`입니다. `Element`에는 `value`가 없으므로 타입 좁히기가 필요합니다.

| 타입 | 주요 프로퍼티 | 용도 |
|---|---|---|
| `Element` | `children`, `classList`, `querySelector` | 일반 요소 |
| `HTMLElement` | `style`, `dataset`, `click` | HTML 요소 |
| `HTMLInputElement` | `value`, `checked`, `files` | 입력 |
| `HTMLFormElement` | `elements`, `submit` | 폼 |
| `Event` | `type`, `target`, `currentTarget` | 이벤트 |
| `CustomEvent<T>` | `detail: T` | 사용자 이벤트 |

`target`은 이벤트가 실제로 발생한 요소이고, `currentTarget`은 리스너가 붙은 요소입니다. 위임 코드에서 둘을 혼동하면 타입 오류와 런타임 오류가 함께 생깁니다.

```ts
button.addEventListener("click", (event) => {
  const target = event.target;
  if (target instanceof HTMLElement) {
    console.log(target.dataset.action);   // dataset 은 DOMStringMap
  }
});
```

## 핵심 개념 3: 이벤트 전파와 위임

브라우저 이벤트는 세 단계로 전파됩니다.

```mermaid
sequenceDiagram
    participant W as window
    participant D as document
    participant B as button
    W->>D: capture
    D->>B: capture
    B->>B: target
    B->>D: bubble
    D->>W: bubble
```

`addEventListener(type, handler, true)` 또는 `{ capture: true }`로 캡처 단계에서 잡을 수 있습니다. 기본은 버블입니다. `stopPropagation()`은 전파를 멈추지만, 남용하면 다른 기능이 함께 죽습니다. `preventDefault()`는 기본 동작(링크 이동, 폼 제출)을 막습니다.

### 이벤트 위임

목록의 각 항목에 리스너를 붙이면 항목 수만큼 리스너가 생깁니다. 부모 하나에만 붙이고 `event.target`에서 가장 가까운 `data-action`을 찾으면 리스너 하나로 처리할 수 있습니다.

```ts
list.addEventListener("click", (event) => {
  const target = event.target;
  if (!(target instanceof Element)) return;
  const action = target.closest<HTMLElement>("[data-action]");
  if (!action) return;
  switch (action.dataset.action) {
    case "open": openOrder(action.dataset.id!); break;
    case "delete": deleteOrder(action.dataset.id!); break;
  }
});
```

위임은 동적으로 추가된 항목에도 자동으로 적용되고, 리스너 해제도 한 번이면 됩니다. 단, `closest`는 DOM 트리를 올라가므로 아주 깊은 트리에서는 비용이 있습니다. `data-id` 같은 값은 문자열이므로 검증이 필요합니다.

### 리스너 정리

SPA에서 컴포넌트가 사라져도 `window`·`document` 리스너가 남으면 메모리 누수와 중복 실행이 생깁니다. `AbortSignal`을 쓰면 한 번에 정리할 수 있습니다.

```ts
const controller = new AbortController();
window.addEventListener("resize", onResize, { signal: controller.signal });
window.addEventListener("scroll", onScroll, { signal: controller.signal });

// 정리 시점
controller.abort();
```

`{ once: true }`는 첫 이벤트 후 자동 해제됩니다. `{ passive: true }`는 스크롤·터치 리스너에서 기본 동작을 막지 않음을 브라우저에 알려 스크롤 성능을 높입니다.

```ts
window.addEventListener("touchstart", onTouch, { passive: true });
```

## 핵심 개념 4: fetch와 웹 표준 API

`fetch`는 Promise 기반 HTTP 클라이언트입니다. **HTTP 오류(4xx·5xx)에도 reject하지 않는다**는 점이 중요합니다. `response.ok`를 직접 확인해야 합니다.

```ts
const response = await fetch("/api/orders/A-1001", {
  headers: { accept: "application/json" },
});
if (!response.ok) throw new Error(`HTTP ${response.status}`);
const data: unknown = await response.json();
```

`response.json()`은 `any`를 돌려줍니다. TypeScript의 타입은 이 값을 검증하지 않으므로, 05-02에서 배운 것처럼 경계에서 스키마로 검증합니다.

```ts
const OrderSchema = z.object({
  id: z.string(),
  amount: z.number().nonnegative(),
});
const order = OrderSchema.parse(await response.json());
```

`AbortController`로 요청을 취소합니다. 검색 자동완성처럼 이전 요청을 버려야 할 때 필수입니다.

```ts
const controller = new AbortController();
fetch(url, { signal: controller.signal });
controller.abort();   // AbortError 로 reject
```

`AbortSignal.timeout(ms)`는 타임아웃을 간단히 만듭니다. 다만 브라우저·Node 버전에 따라 지원이 다르므로 확인하세요.

```ts
const response = await fetch(url, { signal: AbortSignal.timeout(3_000) });
```

`URL`·`URLSearchParams`는 쿼리 문자열을 안전하게 만듭니다.

```ts
const url = new URL("/api/orders", location.origin);
url.searchParams.set("status", "paid");
url.searchParams.set("page", "2");
```

`Headers`는 헤더 이름의 대소문자를 정규화합니다. `headers.get("content-type")`과 `get("Content-Type")`은 같습니다.

### CORS와 쿠키

브라우저의 `fetch`는 동일 출처 정책과 CORS의 적용을 받습니다. 다른 출처에 요청하려면 서버가 `Access-Control-Allow-Origin`을 응답해야 합니다. 쿠키를 주고받으려면 `credentials: "include"`와 서버의 `Access-Control-Allow-Credentials`가 모두 필요합니다. 이때 `Allow-Origin: *`는 사용할 수 없습니다.

## 핵심 개념 5: SSR과 hydration

서버에서 HTML을 만들어 보내면 첫 화면이 빨리 보입니다(SSR). 하지만 HTML에는 이벤트 핸들러가 없습니다. 브라우저가 JavaScript를 로드하고 **hydrate**해야 상호작용이 됩니다.

```mermaid
flowchart LR
    A["서버 렌더 HTML"] --> B["브라우저 표시<br/>TTFB 빠름"]
    B --> C["JS 로드"]
    C --> D["Hydration<br/>이벤트 연결"]
    D --> E["상호작용 가능"]
```

hydration 중에는 서버 HTML과 클라이언트 렌더 결과가 같아야 합니다. `Date.now()`·`Math.random()`·`window` 접근을 렌더 본문에서 쓰면 서버와 클라이언트 결과가 달라져 hydration mismatch가 납니다.

```tsx
// 서버와 클라이언트 결과가 다를 수 있음
<p>{new Date().toLocaleTimeString()}</p>

// 마운트 후에만 시간 표시
const [now, setNow] = useState<string | null>(null);
useEffect(() => setNow(new Date().toLocaleTimeString()), []);
return <p>{now ?? "—"}</p>;
```

`window`·`document`·`localStorage`는 서버에 없습니다. 모듈 최상위에서 접근하면 SSR 빌드가 실패합니다. `useEffect` 안이나 `typeof window !== "undefined"` 가드 뒤에서 사용하세요.

## 핵심 개념 6: DOM을 직접 다루는 기준

프레임워크를 쓰면 DOM을 직접 조작하지 않는 것이 원칙입니다. React가 관리하는 노드를 직접 바꾸면 다음 렌더에서 덮어쓰이거나 충돌합니다. 예외는 다음과 같습니다.

- 포커스·스크롤 위치·캔버스·비디오 제어처럼 프레임워크가 표현하지 않는 상태
- 서드파티 라이브러리 초기화
- 측정(`getBoundingClientRect`)과 애니메이션

이때도 `ref`를 통해 해당 노드만 다루고, 생명주기에 맞춰 정리합니다.

```tsx
function VideoPlayer({ src }: { src: string }) {
  const ref = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    const video = ref.current;
    if (!video) return;
    const controller = new AbortController();
    video.addEventListener("ended", onEnded, { signal: controller.signal });
    return () => controller.abort();
  }, []);

  return <video ref={ref} src={src} controls />;
}
```

## 실무에서는

**측정 먼저.** 스크롤 버벅임은 Layout인지 Paint인지 Composite인지에 따라 해결이 다릅니다. DevTools Performance 패널로 프레임을 기록하세요.

**이미지 크기 명시.** `width`·`height` 또는 `aspect-ratio`가 없으면 이미지 로드 후 Layout이 밀립니다(CLS). 반응형 이미지는 `srcset`·`sizes`를 사용합니다.

**폰트 로딩.** `font-display: swap`과 preload로 텍스트가 보이지 않는 시간을 줄입니다. 웹 폰트 교체 시 Layout 이동도 고려하세요.

**이벤트 리스너는 컴포넌트 수명에 묶기.** `AbortSignal`·정리 함수를 습관화합니다.

**fetch 래퍼 하나로.** 타임아웃·에러 형식·요청 ID·검증을 공통 래퍼에 모으면 호출부가 단순해집니다.

**접근성은 DOM의 일부.** 버튼은 `<button>`, 링크는 `<a>`를 씁니다. `div`에 `onClick`을 붙이면 키보드·스크린리더 접근성이 깨집니다. 자세한 내용은 07-05에서 다룹니다.

**브라우저 호환성.** `AbortSignal.timeout`·`structuredClone`·`Array.prototype.at` 같은 API는 대상 브라우저 지원을 확인하고, 필요하면 폴리필이나 대체 구현을 씁니다.

▶ 오른쪽 IDE의 `examples/01_events.ts` 를 실행해 보세요. `once`·`AbortSignal` 정리, CustomEvent, 캡처·버블 경로와 이벤트 위임을 확인합니다. 이어서 `examples/02_rendering.ts` 에서 레이아웃 스래싱과 프레임 배치를, `examples/03_fetch_types.ts` 에서 zod 검증·HTTP 오류·취소를 확인하세요.

## 정리

- 브라우저는 DOM·CSSOM → Render Tree → Layout → Paint → Composite 순서로 화면을 만듭니다.
- 스타일 변경은 Layout·Paint·Composite 중 어디까지 유발하는지에 따라 비용이 다릅니다.
- 읽기와 쓰기를 번갈아 하면 레이아웃 스래싱이 발생하므로 읽기를 모아서 처리합니다.
- DOM 타입은 `Element`·`HTMLElement`·`HTMLInputElement`로 나뉘며, null 검사와 좁히기가 필요합니다.
- 이벤트는 캡처 → target → 버블로 전파되며, 위임은 리스너 수를 줄입니다.
- `AbortSignal`로 리스너와 요청을 함께 정리할 수 있습니다.
- `fetch`는 HTTP 오류에 reject하지 않으므로 `response.ok`를 확인하고, 응답은 스키마로 검증합니다.
- SSR은 첫 화면을 빠르게 하지만 hydration 전에는 상호작용이 없고, 서버·클라이언트 렌더가 일치해야 합니다.

실습 과제(`exercise.ts`)에서는 `closestDataAction`으로 이벤트 위임의 핵심을 구현하고, `fetchJson`으로 HTTP 오류·JSON 오류·스키마 불일치·네트워크 오류·취소를 구분하는 타입 있는 래퍼를 완성합니다.

## 다음 강의 예고

DOM을 직접 다루는 대신 컴포넌트로 UI를 조립하는 방법이 필요합니다. [React + TypeScript](/courses/typescript/07-frontend/02-react-typescript)에서는 props·children·판별 유니온 props, hooks의 타입, 이벤트 핸들러 타입, 제네릭 컴포넌트를 다루고 서버 렌더링으로 결과를 확인합니다.

## 더 읽을거리

- [MDN — DOM 소개](https://developer.mozilla.org/ko/docs/Web/API/Document_Object_Model/Introduction)
- [MDN — 이벤트 전파](https://developer.mozilla.org/ko/docs/Learn/JavaScript/Building_blocks/Events#event_bubbling_and_capture)
- [MDN — fetch](https://developer.mozilla.org/ko/docs/Web/API/Fetch_API)
- [web.dev — Rendering performance](https://web.dev/articles/rendering-performance)
- [web.dev — Avoid large, complex layouts and layout thrashing](https://web.dev/articles/avoid-large-complex-layouts-and-layout-thrashing)
- [TypeScript — DOM lib](https://www.typescriptlang.org/docs/handbook/dom-manipulation.html)
