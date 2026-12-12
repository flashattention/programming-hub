// 실습: 회원가입 폼 reducer 와 접근성 있는 필드
//
// 1. validateSignup(values) → Partial<Record<Field, string>>
//    - email: 이메일 형식
//    - name: 2자 이상
//    - plan: "free" | "pro"
//    - terms: true 여야 함
//    - 첫 오류 메시지만 필드별로 담습니다.
//
// 2. signupReducer(state, action)
//    - change: 값을 바꾸고, 이미 touched 인 필드라면 전체를 재검증. status 는 "idle"
//    - blur: touched[field]=true, 전체 검증
//    - submit: 전체 검증, 모든 필드를 touched 로, 오류가 없으면 "submitting" 아니면 "idle"
//    - succeeded: status "success"
//    - reset: initialSignupState
//
// 3. SignupForm
//    - <form noValidate> 안에 email·name 입력, 요금제 radio fieldset/legend, 약관 checkbox.
//    - 오류가 있고 touched 인 필드만 aria-invalid={true}, aria-describedby="{id}-error" 를 붙입니다.
//    - 오류 메시지는 <p id="{id}-error" role="alert"> 로 렌더링합니다.
//    - state.status 가 "submitting" 이면 제출 버튼을 disabled 로 렌더링합니다.

import assert from "node:assert/strict";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { z } from "zod";

export type Plan = "free" | "pro";
export type SignupValues = { email: string; name: string; plan: Plan; terms: boolean };
export type Field = keyof SignupValues;
export type SignupErrors = Partial<Record<Field, string>>;

export type SignupState = {
  values: SignupValues;
  errors: SignupErrors;
  touched: Partial<Record<Field, boolean>>;
  status: "idle" | "submitting" | "success";
};

export type SignupAction =
  | { type: "change"; field: Field; value: string | boolean }
  | { type: "blur"; field: Field }
  | { type: "submit" }
  | { type: "succeeded" }
  | { type: "reset" };

export const initialSignupState: SignupState = {
  values: { email: "", name: "", plan: "free", terms: false },
  errors: {},
  touched: {},
  status: "idle",
};

const SignupSchema = z.object({
  email: z.email("이메일 형식이 아닙니다"),
  name: z.string().min(2, "이름은 2자 이상이어야 합니다"),
  plan: z.enum(["free", "pro"]),
  terms: z.literal(true, { message: "약관에 동의해야 합니다" }),
});

export function validateSignup(values: SignupValues): SignupErrors {
  const result = SignupSchema.safeParse(values);
  if (result.success) return {};
  const errors: SignupErrors = {};
  for (const issue of result.error.issues) {
    const field = issue.path[0];
    if (typeof field === "string" && errors[field as Field] === undefined) {
      errors[field as Field] = issue.message;
    }
  }
  return errors;
}

export function signupReducer(state: SignupState, action: SignupAction): SignupState {
  switch (action.type) {
    case "change": {
      const values = { ...state.values, [action.field]: action.value } as SignupValues;
      return {
        ...state,
        values,
        errors: state.touched[action.field] ? validateSignup(values) : state.errors,
        status: "idle",
      };
    }
    case "blur": {
      const touched = { ...state.touched, [action.field]: true };
      return { ...state, touched, errors: validateSignup(state.values) };
    }
    case "submit": {
      const errors = validateSignup(state.values);
      return {
        ...state,
        errors,
        touched: { email: true, name: true, plan: true, terms: true },
        status: Object.keys(errors).length === 0 ? "submitting" : "idle",
      };
    }
    case "succeeded":
      return { ...state, status: "success" };
    case "reset":
      return initialSignupState;
    default: {
      const exhaustive: never = action;
      return exhaustive;
    }
  }
}

export type SignupFormProps = {
  state: SignupState;
  onChange: (field: Field, value: string | boolean) => void;
  onBlur: (field: Field) => void;
  onSubmit: () => void;
};

export function SignupForm({ state, onChange, onBlur, onSubmit }: SignupFormProps): React.ReactNode {
  const errorFor = (field: Field): string | undefined =>
    state.touched[field] ? state.errors[field] : undefined;

  return (
    <form noValidate onSubmit={(event) => { event.preventDefault(); onSubmit(); }}>
      <div>
        <label htmlFor="email">이메일</label>
        <input
          id="email"
          type="email"
          autoComplete="email"
          value={state.values.email}
          aria-invalid={errorFor("email") ? true : undefined}
          aria-describedby={errorFor("email") ? "email-error" : undefined}
          onChange={(event) => onChange("email", event.currentTarget.value)}
          onBlur={() => onBlur("email")}
        />
        {errorFor("email") ? <p id="email-error" role="alert">{errorFor("email")}</p> : null}
      </div>

      <div>
        <label htmlFor="name">이름</label>
        <input
          id="name"
          value={state.values.name}
          aria-invalid={errorFor("name") ? true : undefined}
          aria-describedby={errorFor("name") ? "name-error" : undefined}
          onChange={(event) => onChange("name", event.currentTarget.value)}
          onBlur={() => onBlur("name")}
        />
        {errorFor("name") ? <p id="name-error" role="alert">{errorFor("name")}</p> : null}
      </div>

      <fieldset>
        <legend>요금제</legend>
        <label>
          <input
            type="radio"
            name="plan"
            value="free"
            checked={state.values.plan === "free"}
            onChange={() => onChange("plan", "free")}
          />
          무료
        </label>
        <label>
          <input
            type="radio"
            name="plan"
            value="pro"
            checked={state.values.plan === "pro"}
            onChange={() => onChange("plan", "pro")}
          />
          프로
        </label>
      </fieldset>

      <div>
        <label>
          <input
            type="checkbox"
            checked={state.values.terms}
            aria-invalid={errorFor("terms") ? true : undefined}
            aria-describedby={errorFor("terms") ? "terms-error" : undefined}
            onChange={(event) => onChange("terms", event.currentTarget.checked)}
            onBlur={() => onBlur("terms")}
          />
          이용약관에 동의합니다
        </label>
        {errorFor("terms") ? <p id="terms-error" role="alert">{errorFor("terms")}</p> : null}
      </div>

      <button type="submit" disabled={state.status === "submitting"}>가입하기</button>
      {state.status === "success" ? <p role="status">가입이 완료되었습니다</p> : null}
    </form>
  );
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
let state = { ...initialSignupState };
state = signupReducer(state, { type: "change", field: "email", value: "bad" });
assert.deepEqual(state.errors, {}, "터치 전에는 오류를 표시하지 않습니다");

state = signupReducer(state, { type: "blur", field: "email" });
assert.equal(state.touched.email, true, "blur 는 touched 를 표시합니다");
assert.match(state.errors.email ?? "", /이메일/, "이메일 오류가 있어야 합니다");

state = signupReducer(state, { type: "change", field: "email", value: "buyer@example.com" });
assert.equal(state.errors.email, undefined, "유효한 값으로 바꾸면 오류가 사라집니다");

state = signupReducer(state, { type: "submit" });
assert.equal(state.status, "idle", "오류가 있으면 제출 상태로 가지 않습니다");
assert.equal(state.touched.name, true, "submit 은 모든 필드를 touched 로 만듭니다");
assert.ok(state.errors.name, "이름 오류가 있어야 합니다");
assert.ok(state.errors.terms, "약관 오류가 있어야 합니다");

state = signupReducer(state, { type: "change", field: "name", value: "김민수" });
state = signupReducer(state, { type: "change", field: "terms", value: true });
state = signupReducer(state, { type: "submit" });
assert.equal(state.status, "submitting", "유효하면 submitting 입니다");
assert.deepEqual(state.errors, {}, "모든 오류가 해결되어야 합니다");

state = signupReducer(state, { type: "succeeded" });
assert.equal(state.status, "success", "성공 상태를 반영합니다");
assert.deepEqual(signupReducer(state, { type: "reset" }), initialSignupState, "reset 은 초기 상태입니다");

const invalidState: SignupState = {
  values: { email: "bad", name: "김", plan: "free", terms: false },
  errors: { email: "이메일 형식이 아닙니다", name: "이름은 2자 이상이어야 합니다", terms: "약관에 동의해야 합니다" },
  touched: { email: true, name: true, terms: true },
  status: "submitting",
};

const html = renderToStaticMarkup(
  <SignupForm state={invalidState} onChange={() => {}} onBlur={() => {}} onSubmit={() => {}} />,
);
assert.ok(html.includes('label for="email"'), "label 과 input 이 연결되어야 합니다");
assert.ok(html.includes('aria-invalid="true"'), "오류 필드에 aria-invalid 가 있어야 합니다");
assert.ok(html.includes('aria-describedby="email-error"'), "오류 설명이 연결되어야 합니다");
assert.ok(html.includes('id="email-error"') && html.includes('role="alert"'), "오류 메시지에 role=alert 가 있어야 합니다");
assert.ok(html.includes("<fieldset>") && html.includes("<legend>요금제</legend>"), "라디오 그룹은 fieldset/legend 를 씁니다");
assert.ok(html.includes('type="checkbox"'), "약관 체크박스가 있어야 합니다");
assert.ok(/<button[^>]*disabled/.test(html), "submitting 중에는 버튼이 비활성화됩니다");

console.log("✅ 모든 테스트 통과!");
