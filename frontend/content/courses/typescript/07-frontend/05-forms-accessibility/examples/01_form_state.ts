// 폼 상태 reducer: 값·터치·오류·제출 상태
import { z } from "zod";

const SignupSchema = z.object({
  email: z.email("이메일 형식이 아닙니다"),
  name: z.string().min(2, "이름은 2자 이상이어야 합니다"),
  plan: z.enum(["free", "pro"]),
});

type Values = z.infer<typeof SignupSchema>;
type Field = keyof Values;
type Errors = Partial<Record<Field, string>>;

type FormState = {
  values: Values;
  errors: Errors;
  touched: Partial<Record<Field, boolean>>;
  status: "idle" | "submitting" | "success";
};

type Action =
  | { type: "change"; field: Field; value: string }
  | { type: "blur"; field: Field }
  | { type: "submit" }
  | { type: "succeeded" }
  | { type: "reset" };

const initial: FormState = {
  values: { email: "", name: "", plan: "free" },
  errors: {},
  touched: {},
  status: "idle",
};

// 1. 검증은 한 곳에서. 스키마 이슈를 필드별 메시지로 바꿉니다.
function validate(values: Values): Errors {
  const result = SignupSchema.safeParse(values);
  if (result.success) return {};
  const errors: Errors = {};
  for (const issue of result.error.issues) {
    const field = issue.path[0];
    if (typeof field === "string" && !(field in errors)) {
      errors[field as Field] = issue.message;
    }
  }
  return errors;
}

// 2. change 는 값을 바꾸고, 이미 터치한 필드라면 즉시 재검증합니다.
//    blur 는 해당 필드를 터치로 표시하고 검증합니다.
function reducer(state: FormState, action: Action): FormState {
  switch (action.type) {
    case "change": {
      const values = { ...state.values, [action.field]: action.value } as Values;
      const errors = state.touched[action.field] ? validate(values) : state.errors;
      return { ...state, values, errors, status: "idle" };
    }
    case "blur": {
      const touched = { ...state.touched, [action.field]: true };
      const errors = validate(state.values);
      return { ...state, touched, errors };
    }
    case "submit": {
      const errors = validate(state.values);
      const touched = { email: true, name: true, plan: true } as Record<Field, boolean>;
      return { ...state, errors, touched, status: Object.keys(errors).length === 0 ? "submitting" : "idle" };
    }
    case "succeeded":
      return { ...state, status: "success" };
    case "reset":
      return initial;
    default: {
      const exhaustive: never = action;
      return exhaustive;
    }
  }
}

let state = reducer(initial, { type: "change", field: "email", value: "not-an-email" });
state = reducer(state, { type: "blur", field: "email" });
console.log("blur 후 오류:", state.errors);

state = reducer(state, { type: "change", field: "email", value: "buyer@example.com" });
console.log("수정 후 오류:", state.errors);

state = reducer(state, { type: "submit" });
console.log("제출 시도:", state.status, state.touched, Object.keys(state.errors));

state = reducer(state, { type: "change", field: "name", value: "김민수" });
state = reducer(state, { type: "submit" });
console.log("유효 제출:", state.status);

state = reducer(state, { type: "succeeded" });
console.log("성공 상태:", state.status);
