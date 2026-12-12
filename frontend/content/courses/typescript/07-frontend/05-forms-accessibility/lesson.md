---
title: "폼·검증·접근성"
summary: "제어·비제어 컴포넌트의 차이와 검증 시점을 이해하고, zod 스키마를 클라이언트와 서버가 공유합니다. 레이블·오류 요약·aria 속성·키보드 내비게이션까지 접근성 있는 폼을 설계합니다."
duration: 55
level: 중급
tags: [typescript, react, forms, validation, accessibility, aria]
requiresKey: false
objectives:
  - "제어 컴포넌트와 비제어 컴포넌트를 상황에 맞게 선택하고 FormData로 값을 읽을 수 있다"
  - "검증 시점(change·blur·submit)을 설계해 사용자에게 과도한 오류를 보여 주지 않을 수 있다"
  - "zod 스키마를 클라이언트 폼과 서버 액션이 공유해 검증 규칙을 한 곳에서 관리할 수 있다"
  - "레이블·aria-invalid·aria-describedby·오류 요약으로 스크린리더가 이해하는 폼을 만들 수 있다"
  - "fieldset·legend·키보드 포커스·오류 포커스 이동으로 접근성 있는 상호작용을 설계할 수 있다"
---

## 왜 필요한가요?

폼은 사용자가 가장 자주 실패하는 화면입니다. 이메일 형식이 틀렸는데 아무 메시지가 없거나, 오류가 떠도 어느 입력인지 알 수 없거나, 키보드로 라디오 버튼을 선택할 수 없으면 사용자는 이탈합니다. 접근성은 특별한 사용자만의 문제가 아니라 **모든 사용자의 입력 경험**입니다.

```tsx
// 접근성도, 검증도 없는 폼
<form>
  <input placeholder="이메일" />
  <button>가입</button>
</form>
```

placeholder는 레이블이 아닙니다. 입력을 시작하면 사라지고, 스크린리더가 항상 읽어 주지도 않습니다. 오류 메시지를 시각적으로만 표시하면 색각 이상·스크린리더 사용자는 알 수 없습니다.

이번 강의는 폼을 **상태·검증·마크업·포커스** 네 층으로 나눠 설계합니다. React의 제어/비제어, zod 스키마 공유, 서버 액션, ARIA 속성, 키보드 동작을 실제 코드로 정리합니다.

## 핵심 개념 1: 제어 컴포넌트와 비제어 컴포넌트

**제어 컴포넌트**는 React 상태가 입력값을 소유합니다. 입력에 따라 즉시 다른 UI를 바꾸거나 조건부 검증을 할 때 적합합니다.

```tsx
const [email, setEmail] = useState("");
return (
  <input
    id="email"
    value={email}
    onChange={(event) => setEmail(event.currentTarget.value)}
  />
);
```

**비제어 컴포넌트**는 DOM이 값을 소유하고, 제출 시 `FormData`로 읽습니다. 입력이 많고 즉시 반응이 필요 없을 때 코드가 단순합니다.

```tsx
function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  const email = String(data.get("email") ?? "");
}
```

| 기준 | 제어 | 비제어 |
|---|---|---|
| 값 소유 | React state | DOM |
| 즉시 검증·조건부 UI | 쉬움 | 어려움 |
| 입력이 많을 때 | 상태·렌더 증가 | 코드 단순 |
| 서버 액션·네이티브 폼 | 추가 작업 | 자연스러움 |
| 파일 입력 | 제한적 | `FormData`로 간단 |

파일 입력(`<input type="file">`)은 보안상 값을 프로그램으로 설정할 수 없으므로 비제어로 다룹니다. `FormData.get("file")`은 `File`을 돌려줍니다.

```ts
const file = formData.get("receipt");
if (!(file instanceof File)) throw new Error("파일이 없습니다");
if (file.size > 5 * 1024 * 1024) throw new Error("5MB 이하만 업로드할 수 있습니다");
```

### FormData의 함정

`Object.fromEntries(formData)`는 같은 키의 여러 값을 **마지막 하나로 덮어씁니다.** 체크박스 그룹·다중 선택은 `getAll`을 씁니다.

```ts
const tags = formData.getAll("tags").map(String);
```

체크박스는 선택되지 않으면 `null`입니다. `"on"`이라는 문자열이 오는 것은 기본값일 뿐, 서버에서 `true`로 해석해야 합니다.

```ts
const agreed = formData.get("terms") === "on";
```

## 핵심 개념 2: 검증 시점

검증 시점은 사용자 경험을 크게 바꿉니다.

| 시점 | 장점 | 단점 |
|---|---|---|
| change(입력 중) | 즉시 피드백 | 첫 글자부터 빨간 오류 |
| blur(포커스 아웃) | 입력 완료 후 피드백 | 수정 중에는 늦게 보임 |
| submit | 방해 없음 | 제출 후에야 알 수 있음 |
| 조합 | 터치 후 change | 구현이 조금 복잡 |

권장 패턴은 **blur에서 터치 표시, 이후 change에서 재검증**입니다.

```ts
case "blur": {
  const touched = { ...state.touched, [field]: true };
  return { ...state, touched, errors: validate(state.values) };
}
case "change": {
  const values = { ...state.values, [field]: value };
  const errors = state.touched[field] ? validate(values) : state.errors;
  return { ...state, values, errors, status: "idle" };
}
```

`submit`에서는 모든 필드를 터치로 표시하고 전체를 검증합니다. 오류가 있으면 첫 오류 필드로 포커스를 옮깁니다.

```ts
if (errors.email) document.getElementById("email")?.focus();
```

서버 검증은 별도로 필요합니다. 클라이언트 검증은 UX이고, 서버 검증은 보안입니다. 클라이언트를 우회한 요청을 막을 수 있는 것은 서버뿐입니다.

## 핵심 개념 3: 스키마 공유

zod 스키마를 한 파일에 정의하고 클라이언트 폼과 서버 액션이 함께 가져다 씁니다.

```ts
// lib/schemas/signup.ts
import { z } from "zod";

export const signupSchema = z.object({
  email: z.email("이메일 형식이 아닙니다"),
  name: z.string().min(2, "이름은 2자 이상이어야 합니다"),
  plan: z.enum(["free", "pro"]),
  terms: z.literal(true, { message: "약관에 동의해야 합니다" }),
});

export type SignupInput = z.infer<typeof signupSchema>;
```

```ts
// 서버 액션
const parsed = signupSchema.safeParse({
  email: String(formData.get("email") ?? ""),
  name: String(formData.get("name") ?? ""),
  plan: String(formData.get("plan") ?? ""),
  terms: formData.get("terms") === "on",
});
if (!parsed.success) return { ok: false, issues: parsed.error.issues };
```

```ts
// 클라이언트 폼
const result = signupSchema.safeParse(values);
const errors = result.success ? {} : Object.fromEntries(
  result.error.issues.map((issue) => [String(issue.path[0]), issue.message]),
);
```

주의할 점은 **에러 메시지 위치**입니다. 클라이언트는 필드별 객체가 편하고, 서버는 `issues` 배열이 직렬화에 적합합니다. 한쪽으로 변환하는 함수를 두세요.

```mermaid
flowchart LR
    A["zod 스키마"] --> B["클라이언트 폼 검증"]
    A --> C["서버 액션 검증"]
    B --> D["필드별 오류"]
    C --> E["issues 배열"]
    D --> F["aria-invalid·오류 메시지"]
    E --> G["400·폼 오류"]
```

스키마가 커지면 메시지를 i18n 키로 분리하거나, 서버에서만 상세 규칙을 적용하고 클라이언트에는 요약을 보여 주는 방식도 고려합니다. 중요한 것은 **규칙의 단일 진실**입니다.

## 핵심 개념 4: 접근성 있는 마크업

폼 접근성의 기본은 **레이블·설명·오류의 연결**입니다.

```tsx
<div>
  <label htmlFor="email">이메일</label>
  <p id="email-hint">주문 알림을 받을 주소입니다</p>
  <input
    id="email"
    type="email"
    autoComplete="email"
    aria-invalid={error ? true : undefined}
    aria-describedby={error ? "email-hint email-error" : "email-hint"}
  />
  {error ? <p id="email-error" role="alert">{error}</p> : null}
</div>
```

- `label htmlFor`와 `input id`를 연결합니다. 클릭 영역과 스크린리더 이름이 생깁니다.
- `aria-describedby`는 힌트·오류의 id를 공백으로 구분해 연결합니다.
- `aria-invalid`는 오류가 있을 때만 `true`로 둡니다. 항상 `"false"`를 넣어도 되지만, 없을 때 생략하면 DOM이 깔끔합니다.
- `role="alert"`는 오류가 나타날 때 스크린리더가 즉시 읽도록 합니다. 남용하면 소음이 되므로 필드 오류·요약에만 씁니다.
- `autoComplete`는 브라우저 자동 완성과 인지 부하를 돕습니다. `email`·`name`·`postal-code` 같은 표준 값을 사용하세요.
- `required`는 클라이언트 검증을 브라우저에 맡기지만, 커스텀 메시지와 일관성을 위해 `noValidate` 후 직접 검증하는 팀도 많습니다.

### 그룹과 필드셋

라디오·체크박스 그룹은 `fieldset`과 `legend`로 묶습니다.

```tsx
<fieldset>
  <legend>요금제</legend>
  <label><input type="radio" name="plan" value="free" /> 무료</label>
  <label><input type="radio" name="plan" value="pro" /> 프로</label>
</fieldset>
```

스크린리더는 그룹 이름과 각 선택지를 함께 읽습니다. `div`로만 묶으면 "무료, 라디오 버튼"만 들리고 무엇에 대한 선택인지 알 수 없습니다.

### 오류 요약

제출 실패 시 폼 상단에 오류 요약을 두고, 각 항목을 해당 필드로 링크합니다.

```tsx
<div role="alert" aria-labelledby="error-summary-title">
  <h2 id="error-summary-title">입력한 내용을 확인해 주세요</h2>
  <ul>
    <li><a href="#email">이메일 형식이 아닙니다</a></li>
  </ul>
</div>
```

요약은 **제출 후**에만 보여 주고, 포커스를 요약으로 옮기면 스크린리더 사용자가 오류 존재를 바로 알 수 있습니다.

```ts
summaryRef.current?.focus();
```

`tabIndex={-1}`을 주면 프로그램적 포커스가 가능합니다.

## 핵심 개념 5: 키보드와 포커스

모든 기능은 키보드로 사용할 수 있어야 합니다.

- `Tab`/`Shift+Tab`으로 이동하고, 포커스 표시를 제거하지 않습니다.
- 버튼은 `<button>`, 링크는 `<a>`를 씁니다. `div`에 `onClick`을 붙이면 `Enter`·`Space`가 동작하지 않습니다.
- 라디오 그룹은 화살표 키로 선택지를 이동합니다. 브라우저 기본 동작을 유지하세요.
- 모달은 열릴 때 포커스를 안으로, 닫힐 때 이전 요소로 돌려놓습니다. `Escape`로 닫습니다.
- 비활성 버튼 대신 `aria-disabled`를 쓰면 포커스는 유지하면서 상태를 알릴 수 있습니다. 다만 클릭 핸들러에서도 막아야 합니다.

```tsx
<button type="button" aria-disabled={pending} onClick={() => { if (pending) return; submit(); }}>
  저장
</button>
```

`outline: none`은 포커스 표시를 없애 접근성을 해칩니다. 제거해야 한다면 `:focus-visible`로 대체 스타일을 제공하세요.

```css
:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 2px;
}
```

## 핵심 개념 6: 서버 액션과 폼

Next.js 서버 액션과 `<form action={...}>`를 쓰면 JavaScript 없이도 제출할 수 있습니다. React 19의 `useActionState`는 결과·진행 상태를 폼에 연결합니다.

```tsx
"use client";

import { useActionState } from "react";

type State = { ok: boolean; message?: string };

export function SignupForm({ action }: { action: (state: State, formData: FormData) => Promise<State> }) {
  const [state, formAction, pending] = useActionState(action, { ok: false });
  return (
    <form action={formAction} noValidate>
      <label htmlFor="email">이메일</label>
      <input id="email" name="email" type="email" aria-describedby="email-error" />
      {state.message ? <p id="email-error" role="alert">{state.message}</p> : null}
      <button disabled={pending}>{pending ? "저장 중…" : "가입"}</button>
    </form>
  );
}
```

서버 액션은 공개 POST 엔드포인트이므로 인증·권한·검증을 다시 수행합니다(07-04). 반환값은 UI에 필요한 최소 정보만 담고, 내부 오류 메시지는 노출하지 않습니다.

점진적 향상(progressive enhancement)을 고려하면 `<form action>` + `name` 속성이 중요합니다. JavaScript가 늦게 로드되어도 기본 제출이 동작합니다.

### 폼 테스트

폼은 상태 전이와 마크업을 나눠 테스트합니다. reducer는 순수 함수이므로 blur·change·submit 순서를 그대로 재현할 수 있습니다.

```ts
let state = initialSignupState;
state = reducer(state, { type: "change", field: "email", value: "bad" });
assert.deepEqual(state.errors, {});          // 아직 터치 전
state = reducer(state, { type: "blur", field: "email" });
assert.match(state.errors.email ?? "", /이메일/);
```

마크업은 `renderToStaticMarkup`으로 레이블·`aria-describedby`·`role="alert"`·`fieldset` 연결을 확인합니다. 실제 키보드 탐색·포커스 이동은 브라우저 자동화(Playwright 등)로 검증해야 합니다. 자동 접근성 검사 도구는 유용하지만, "오류 요약으로 포커스가 이동하는가" 같은 상호작용까지 대신하지 못합니다.

서버 액션은 검증 실패·권한 실패·성공을 각각 테스트합니다. 폼에서 숨긴 필드를 조작한 요청도 서버에서 거부되는지 확인하세요.

## 실무에서는

**placeholder를 레이블로 쓰지 않기.** 항상 `<label>`을 둡니다. 시각 디자인상 숨겨야 하면 `sr-only` 클래스를 쓰되 접근성 트리에는 남깁니다.

**오류를 색으로만 구분하지 않기.** 아이콘·텍스트·`role="alert"`를 함께 사용합니다.

**검증 메시지는 구체적으로.** "잘못된 입력" 대신 "이메일 형식이 아닙니다. example@domain.com 형태로 입력하세요."

**제출 중 중복 방지.** 버튼 비활성화·`aria-busy`·서버 멱등성 키를 함께 사용합니다.

**자동 완성·입력 모드.** `autoComplete`, `inputMode="numeric"`, `enterKeyHint`로 모바일 입력을 돕습니다.

**테스트.** `renderToStaticMarkup`으로 레이블·aria 연결을 확인하고, 브라우저 자동화로 키보드 탐색·포커스 이동을 검증합니다. axe 같은 도구로 자동 검사하되, 수동 키보드 테스트를 대체하지 않습니다.

**국제화·오류 문구.** 메시지를 코드에 하드코딩하지 말고 사전으로 분리합니다. 문장이 길어져도 레이아웃이 깨지지 않게 합니다.

▶ 오른쪽 IDE의 `examples/01_form_state.ts` 를 실행해 보세요. 터치·blur·submit에 따른 오류 상태 전이를 확인합니다. 이어서 `examples/02_accessible_markup.tsx` 에서 레이블·오류 요약·fieldset 마크업을, `examples/03_formdata.ts` 에서 비제어 폼과 `FormData` 검증을 확인하세요.

## 정리

- 제어 컴포넌트는 즉시 반응·조건부 UI에, 비제어는 입력이 많거나 서버 액션을 쓸 때 적합합니다.
- `FormData`의 다중 값은 `getAll`, 체크박스는 `"on"`/`null`을 명시적으로 해석합니다.
- 검증은 blur에서 터치, change에서 재검증, submit에서 전체 검증하는 조합이 좋습니다.
- zod 스키마를 클라이언트와 서버가 공유해 규칙의 단일 진실을 만듭니다.
- 레이블·`aria-describedby`·`aria-invalid`·`role="alert"`로 오류를 연결합니다.
- 라디오·체크박스 그룹은 `fieldset`/`legend`로 묶습니다.
- 오류 요약과 포커스 이동으로 제출 실패를 알립니다.
- 모든 기능은 키보드로 사용할 수 있어야 하며, 포커스 표시를 제거하지 않습니다.
- 클라이언트 검증은 UX, 서버 검증은 보안입니다. 둘 다 필요합니다.

실습 과제(`exercise.tsx`)에서는 회원가입 폼 reducer와 접근성 있는 `SignupForm`을 구현합니다. 터치 기반 오류 표시, 제출 상태, `aria-invalid`·`aria-describedby`·`role="alert"`, fieldset/legend, 제출 중 버튼 비활성화를 채점합니다.

## 다음 강의 예고

프론트엔드의 기본기를 모두 다뤘습니다. 마지막 모듈 [툴링과 아키텍처](/courses/typescript/08-tooling-architecture/01-package-managers-monorepo)에서는 패키지 매니저·모노레포·번들러·린트·라이브러리 설계를 다루며, 지금까지 만든 코드를 팀 규모로 운영하는 방법을 정리합니다.

## 더 읽을거리

- [MDN — Forms](https://developer.mozilla.org/ko/docs/Learn/Forms)
- [MDN — ARIA](https://developer.mozilla.org/ko/docs/Web/Accessibility/ARIA)
- [WAI — Forms Tutorial](https://www.w3.org/WAI/tutorials/forms/)
- [web.dev — Learn Forms](https://web.dev/learn/forms)
- [React — Form Actions](https://react.dev/reference/react-dom/components/form)
- [zod 문서](https://zod.dev/)
