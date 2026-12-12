// 이벤트·폼·컨텍스트의 타입
import React, {
  createContext,
  useContext,
  type ChangeEvent,
  type FormEvent,
  type ReactNode,
} from "react";
import { renderToStaticMarkup } from "react-dom/server";

// 1. 폼 이벤트 타입. target 이 아니라 currentTarget 을 쓰면 리스너가 붙은 요소로 좁혀집니다.
function readEmail(event: ChangeEvent<HTMLInputElement>): string {
  return event.currentTarget.value.trim();
}

function handleSubmit(event: FormEvent<HTMLFormElement>): void {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  console.log("제출:", data.get("email"));
}

// 2. 제네릭 Select: options 의 value 타입이 onChange 로 이어집니다.
type Option<T extends string> = { value: T; label: string };

type SelectProps<T extends string> = {
  id: string;
  label: string;
  options: ReadonlyArray<Option<T>>;
  value: T;
  onChange: (value: T) => void;
};

function Select<T extends string>({ id, label, options, value, onChange }: SelectProps<T>) {
  return (
    <div>
      <label htmlFor={id}>{label}</label>
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(event.currentTarget.value as T)}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>{option.label}</option>
        ))}
      </select>
    </div>
  );
}

// 3. 접근성 속성을 props 로 강제합니다. 오류가 있으면 aria-invalid·aria-describedby 가 필요합니다.
type TextFieldProps = {
  id: string;
  label: string;
  value: string;
  error?: string;
  onChange: (value: string) => void;
};

function TextField({ id, label, value, error, onChange }: TextFieldProps) {
  const errorId = `${id}-error`;
  return (
    <div>
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        value={value}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? errorId : undefined}
        onChange={(event) => onChange(event.currentTarget.value)}
      />
      {error ? <p id={errorId} role="alert">{error}</p> : null}
    </div>
  );
}

// 4. Context 는 기본값과 타입을 함께 정합니다. 기본값 null + 커스텀 훅으로 누락을 잡습니다.
type Theme = "light" | "dark";
const ThemeContext = createContext<Theme | null>(null);

function useTheme(): Theme {
  const theme = useContext(ThemeContext);
  if (!theme) throw new Error("ThemeProvider 안에서만 사용할 수 있습니다");
  return theme;
}

function Panel({ children }: { children: ReactNode }) {
  const theme = useTheme();
  return <section data-theme={theme}>{children}</section>;
}

type Plan = "free" | "pro";
const plans: ReadonlyArray<Option<Plan>> = [
  { value: "free", label: "무료" },
  { value: "pro", label: "프로" },
];

const html = renderToStaticMarkup(
  <ThemeContext.Provider value="dark">
    <form onSubmit={handleSubmit} noValidate>
      <TextField id="email" label="이메일" value="" error="이메일을 입력하세요" onChange={() => {}} />
      <Select id="plan" label="요금제" options={plans} value="pro" onChange={() => {}} />
      <Panel>다크 모드 패널</Panel>
      <button type="submit">가입</button>
    </form>
  </ThemeContext.Provider>,
);

console.log(html);

// 5. 이벤트 핸들러를 순수 함수로 분리하면 DOM 없이 검증할 수 있습니다.
const fakeEvent = { currentTarget: { value: "  buyer@example.com  " } } as ChangeEvent<HTMLInputElement>;
console.log("정규화된 이메일:", readEmail(fakeEvent));

// 6. changeQuantity 같은 값 변환은 이벤트가 아니라 값으로 다룹니다.
function toQuantity(input: string): number | null {
  const value = Number(input);
  return Number.isInteger(value) && value > 0 ? value : null;
}
console.log("수량 파싱:", toQuantity("3"), toQuantity("0"), toQuantity("abc"));

// 7. 잘못된 이벤트 타입은 컴파일에서 막힙니다. 실행되지 않는 함수에 둡니다.
const invalidCall = () => {
  // @ts-expect-error input 이벤트를 form 이벤트로 넘길 수 없습니다
  handleSubmit({ currentTarget: { value: "x" } });
};
void invalidCall;
