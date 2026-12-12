// 실습: zod 로 회원가입 입력 검증하기
//
// 아래 두 가지를 완성하세요.
//
// 1. SignupSchema — 다음 규칙을 가진 zod 객체 스키마.
//    - email: 이메일 형식 (z.email())
//    - name: 2자 이상 문자열
//    - age: 숫자로 변환되고(coerce), 정수, 14 이상
//    - plan: "free" | "pro"
//    - marketingOptIn: boolean, 기본값 false
//
// 2. parseSignup(input) — safeParse 로 검증하고 다음 형태로 돌려줍니다.
//    성공: { ok: true, data: Signup }
//    실패: { ok: false, errors: string[] }  (각 오류는 "필드경로: 메시지")
//
// 스키마에서 타입을 추론해 Signup 을 정의하세요.

import assert from "node:assert/strict";
import { z } from "zod";

const SignupSchema = z.object({
  email: z.email(),
  name: z.string().min(2),
  age: z.coerce.number().int().min(14),
  plan: z.enum(["free", "pro"]),
  marketingOptIn: z.boolean().default(false),
});

type Signup = z.infer<typeof SignupSchema>;

type ParseResult = { ok: true; data: Signup } | { ok: false; errors: string[] };

function parseSignup(input: unknown): ParseResult {
  const result = SignupSchema.safeParse(input);
  if (result.success) return { ok: true, data: result.data };
  return {
    ok: false,
    errors: result.error.issues.map((issue) => `${issue.path.join(".") || "(root)"}: ${issue.message}`),
  };
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const good = parseSignup({
  email: "buyer@example.com",
  name: "김민수",
  age: "27",
  plan: "pro",
  marketingOptIn: true,
});
assert.equal(good.ok, true, "올바른 입력은 통과해야 합니다. age 문자열은 숫자로 변환되어야 합니다");
if (good.ok) {
  assert.equal(good.data.email, "buyer@example.com", "email 이 보존되어야 합니다");
  assert.equal(good.data.age, 27, "age 는 coerce 로 숫자 27 이 되어야 합니다");
  assert.equal(good.data.plan, "pro", "plan 은 pro 여야 합니다");
  assert.equal(good.data.marketingOptIn, true, "marketingOptIn 이 보존되어야 합니다");
}

const noMarketing = parseSignup({
  email: "guest@example.com",
  name: "이하늘",
  age: 19,
  plan: "free",
});
assert.equal(noMarketing.ok, true, "marketingOptIn 이 없어도 기본값으로 통과해야 합니다");
if (noMarketing.ok) {
  assert.equal(noMarketing.data.marketingOptIn, false, "marketingOptIn 기본값은 false 입니다");
}

const badEmail = parseSignup({ email: "not-an-email", name: "김민수", age: 27, plan: "free" });
assert.equal(badEmail.ok, false, "이메일 형식이 아니면 실패해야 합니다");
if (!badEmail.ok) {
  assert.ok(badEmail.errors.some((message) => message.includes("email")), "email 필드 오류를 포함해야 합니다");
}

const tooYoung = parseSignup({ email: "kid@example.com", name: "김", age: 12, plan: "free" });
assert.equal(tooYoung.ok, false, "14세 미만은 실패해야 합니다");
if (!tooYoung.ok) {
  assert.ok(tooYoung.errors.some((message) => message.includes("age")), "age 필드 오류를 포함해야 합니다");
  assert.ok(tooYoung.errors.some((message) => message.includes("name")), "name 길이 오류도 함께 보고해야 합니다");
}

const badPlan = parseSignup({ email: "pro@example.com", name: "박서준", age: 30, plan: "enterprise" });
assert.equal(badPlan.ok, false, "허용되지 않은 plan 은 실패해야 합니다");
if (!badPlan.ok) {
  assert.ok(badPlan.errors.some((message) => message.includes("plan")), "plan 필드 오류를 포함해야 합니다");
}

const notObject = parseSignup("hello");
assert.equal(notObject.ok, false, "객체가 아니면 실패해야 합니다");

console.log("✅ 모든 테스트 통과!");
