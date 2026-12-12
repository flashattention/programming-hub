// 폼 상태를 매핑된 타입으로 표현하기: 필드마다 같은 구조를 반복하지 않기
export {};

type CheckoutForm = {
  email: string;
  couponCode: string;
  shippingAddress: string;
  agreeToTerms: boolean;
};

type FieldState<T> = {
  [K in keyof T]: {
    value: T[K];
    error: string | null;
    touched: boolean;
  };
};

type FormErrors<T> = {
  [K in keyof T]?: string;
};

type FormValues<T> = {
  [K in keyof T]: T[K];
};

const initialValues: FormValues<CheckoutForm> = {
  email: "",
  couponCode: "",
  shippingAddress: "",
  agreeToTerms: false,
};

function createState<T extends Record<string, unknown>>(values: T): FieldState<T> {
  const entries = (Object.keys(values) as (keyof T)[]).map((key) => [
    key,
    { value: values[key], error: null, touched: false },
  ]);
  return Object.fromEntries(entries) as FieldState<T>;
}

const form = createState(initialValues);
form.email.value = "buyer@example.com";
form.email.touched = true;
console.log("이메일 필드:", form.email);

// 필드 이름은 CheckoutForm 의 키로 제한됩니다.
function setField<T, K extends keyof T>(state: FieldState<T>, key: K, value: T[K]): void {
  state[key] = { ...state[key], value, touched: true };
}

setField(form, "couponCode", "WELCOME10");
const callWithWrongType = () => {
  // @ts-expect-error — agreeToTerms 는 boolean 입니다
  setField(form, "agreeToTerms", "yes");
};
void callWithWrongType;
console.log("쿠폰 필드:", form.couponCode);

function validate(values: FormValues<CheckoutForm>): FormErrors<CheckoutForm> {
  const errors: FormErrors<CheckoutForm> = {};
  if (!values.email.includes("@")) errors.email = "이메일 형식이 아닙니다";
  if (!values.agreeToTerms) errors.agreeToTerms = "약관에 동의해야 합니다";
  if (values.shippingAddress.trim().length < 5) errors.shippingAddress = "주소를 더 자세히 입력하세요";
  return errors;
}

const errors = validate({ ...initialValues, email: "buyer@example.com" });
console.log("검증 오류:", errors);

// 오류 객체는 일부 키만 가질 수 있습니다. Partial 과 같은 효과를 매핑으로 표현했습니다.
const noErrors: FormErrors<CheckoutForm> = {};
console.log("오류 없음:", noErrors);

// 필드 상태에서 값만 뽑아 제출 payload 를 만듭니다.
function toValues(state: FieldState<CheckoutForm>): FormValues<CheckoutForm> {
  return {
    email: state.email.value,
    couponCode: state.couponCode.value,
    shippingAddress: state.shippingAddress.value,
    agreeToTerms: state.agreeToTerms.value,
  };
}

const payload = toValues(form);
console.log("제출 값:", payload);

// 모든 필드가 같은 구조를 공유하므로 렌더링 코드도 단순해집니다.
const fields = Object.entries(form) as Array<[keyof CheckoutForm, FieldState<CheckoutForm>[keyof CheckoutForm]]>;
for (const [name, field] of fields) {
  console.log(`${name}: value=${String(field.value)}, touched=${field.touched}`);
}
