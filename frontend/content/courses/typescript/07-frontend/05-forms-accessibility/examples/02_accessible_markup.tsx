// 접근성 있는 폼 마크업
import React, { type ReactNode } from "react";
import { renderToStaticMarkup } from "react-dom/server";

type FieldProps = {
  id: string;
  label: string;
  value: string;
  error?: string;
  hint?: string;
  required?: boolean;
  type?: "text" | "email";
  autoComplete?: string;
  onChange: (value: string) => void;
};

function Field({ id, label, value, error, hint, required, type = "text", autoComplete, onChange }: FieldProps) {
  const hintId = `${id}-hint`;
  const errorId = `${id}-error`;
  const describedBy = [hint ? hintId : null, error ? errorId : null].filter(Boolean).join(" ") || undefined;

  return (
    <div>
      <label htmlFor={id}>
        {label}
        {required ? <span aria-hidden="true"> *</span> : null}
      </label>
      {hint ? <p id={hintId}>{hint}</p> : null}
      <input
        id={id}
        type={type}
        value={value}
        required={required}
        autoComplete={autoComplete}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        onChange={(event) => onChange(event.currentTarget.value)}
      />
      {error ? <p id={errorId} role="alert">{error}</p> : null}
    </div>
  );
}

// 1. 오류 요약은 폼 상단에 두고, 각 오류를 해당 필드로 연결합니다.
function ErrorSummary({ errors }: { errors: Array<{ field: string; message: string }> }) {
  if (errors.length === 0) return null;
  return (
    <div role="alert" aria-labelledby="error-summary-title">
      <h2 id="error-summary-title">입력한 내용을 확인해 주세요</h2>
      <ul>
        {errors.map((error) => (
          <li key={error.field}><a href={`#${error.field}`}>{error.message}</a></li>
        ))}
      </ul>
    </div>
  );
}

function SignupForm({ children }: { children?: ReactNode }) {
  return (
    <form noValidate aria-labelledby="signup-title">
      <h1 id="signup-title">회원가입</h1>
      <ErrorSummary errors={[{ field: "email", message: "이메일 형식이 아닙니다" }]} />
      <Field
        id="email"
        label="이메일"
        type="email"
        autoComplete="email"
        required
        value=""
        hint="주문 알림을 받을 주소입니다"
        error="이메일 형식이 아닙니다"
        onChange={() => {}}
      />
      <fieldset>
        <legend>요금제</legend>
        <label><input type="radio" name="plan" value="free" defaultChecked /> 무료</label>
        <label><input type="radio" name="plan" value="pro" /> 프로</label>
      </fieldset>
      <label>
        <input type="checkbox" name="terms" required /> 이용약관에 동의합니다
      </label>
      {children}
      <button type="submit">가입하기</button>
    </form>
  );
}

const html = renderToStaticMarkup(<SignupForm />);
console.log(html);

// 2. 레이블·설명·오류가 모두 연결됐는지 문자열로 확인할 수 있습니다.
console.log("label 연결:", html.includes('label for="email"'));
console.log("설명 연결:", html.includes('aria-describedby="email-hint email-error"'));
console.log("오류 표시:", html.includes('aria-invalid="true"') && html.includes('role="alert"'));
console.log("그룹:", html.includes("<fieldset>") && html.includes("<legend>요금제</legend>"));
