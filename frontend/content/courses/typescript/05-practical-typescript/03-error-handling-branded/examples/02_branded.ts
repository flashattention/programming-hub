// 브랜드 타입: 검증된 값을 도메인 타입으로 승격하기
export {};

declare const brand: unique symbol;
type Brand<T, B extends string> = T & { readonly [brand]: B };

type UserId = Brand<string, "UserId">;
type Email = Brand<string, "Email">;
type Cents = Brand<number, "Cents">;

type Result<T, E> = { ok: true; value: T } | { ok: false; error: E };

function asUserId(input: string): Result<UserId, string> {
  if (!/^U-\d{4,}$/.test(input)) return { ok: false, error: "사용자 ID는 U-숫자 형식입니다" };
  return { ok: true, value: input as UserId };
}

function asEmail(input: string): Result<Email, string> {
  const normalized = input.trim().toLowerCase();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalized)) {
    return { ok: false, error: "이메일 형식이 아닙니다" };
  }
  return { ok: true, value: normalized as Email };
}

function asCents(input: number): Result<Cents, string> {
  if (!Number.isInteger(input) || input < 0) {
    return { ok: false, error: "금액은 0 이상의 정수(센트)여야 합니다" };
  }
  return { ok: true, value: input as Cents };
}

function addCents(a: Cents, b: Cents): Cents {
  return (a + b) as Cents;
}

const userId = asUserId("U-1001");
if (userId.ok) {
  console.log("사용자:", userId.value);
  // @ts-expect-error — 브랜드가 없는 일반 문자열은 UserId 자리에 넣을 수 없습니다
  const raw: UserId = "U-9999";
  void raw;
}

const email = asEmail(" Buyer@Example.COM ");
if (email.ok) console.log("이메일:", email.value);

const cents = asCents(36000);
if (cents.ok) {
  const total = addCents(cents.value, asCents(1500).ok ? (1500 as Cents) : (0 as Cents));
  console.log("합계(센트):", total);
}

console.log("잘못된 ID:", asUserId("user-1"));
console.log("잘못된 이메일:", asEmail("not-an-email"));
console.log("잘못된 금액:", asCents(-100));

// 브랜드는 구조적 타이핑의 구멍을 막는 데 유용하지만, 단언으로 우회할 수 있습니다.
// as 단언은 검증을 대체하지 않습니다. 반드시 스마트 생성자를 통하게 하세요.
function unsafeUserId(input: string): UserId {
  return input as UserId;   // 검증 없음: 코드 리뷰에서 걸러야 합니다
}
console.log("위험한 생성:", unsafeUserId("anything"));

// zod 같은 스키마 라이브러리도 brand 를 지원합니다.
// const UserIdSchema = z.string().regex(/^U-\d+$/).brand<"UserId">();
// type UserIdFromZod = z.infer<typeof UserIdSchema>;

// 브랜드 타입은 런타임에 추가 필드를 만들지 않습니다.
const plain = "U-1001";
const branded = plain as UserId;
console.log("런타임 값은 그대로:", branded, typeof branded);
