// 실습: Result 패턴과 브랜드 타입
//
// 아래 다섯 가지를 완성하세요.
//
// 1. map(result, fn)      — 성공 값에 fn 을 적용하고, 실패는 그대로 전달.
// 2. flatMap(result, fn)  — fn 이 Result 를 돌려주는 경우. 실패는 그대로 전달.
// 3. unwrapOr(result, fallback) — 성공이면 값, 실패면 fallback.
// 4. asUserId(input)      — "U-" + 숫자 4자리 이상만 통과시켜 UserId 로 승격.
//                            실패하면 { ok: false, error: "..." }.
// 5. toHttpError(error)   — AppError 면 { status, code }, 그 외에는 500/INTERNAL.
//
// ok·err·Result·Brand·AppError 는 이미 정의되어 있습니다.

import assert from "node:assert/strict";

type Result<T, E> = { ok: true; value: T } | { ok: false; error: E };

function ok<T>(value: T): Result<T, never> {
  return { ok: true, value };
}
function err<E>(error: E): Result<never, E> {
  return { ok: false, error };
}

function map<T, U, E>(result: Result<T, E>, fn: (value: T) => U): Result<U, E> {
  // TODO: result.ok 이면 ok(fn(result.value)), 아니면 result
  return result as unknown as Result<U, E>;
}

function flatMap<T, U, E>(result: Result<T, E>, fn: (value: T) => Result<U, E>): Result<U, E> {
  // TODO: result.ok 이면 fn(result.value), 아니면 result
  return result as unknown as Result<U, E>;
}

function unwrapOr<T, E>(result: Result<T, E>, fallback: T): T {
  // TODO: result.ok ? result.value : fallback
  return fallback;
}

declare const brand: unique symbol;
type Brand<T, B extends string> = T & { readonly [brand]: B };
type UserId = Brand<string, "UserId">;

function asUserId(input: string): Result<UserId, string> {
  // TODO: /^U-\d{4,}$/ 로 검증하고 통과하면 ok(input as UserId)
  return ok(input as UserId);
}

type ErrorCode = "NOT_FOUND" | "VALIDATION" | "INTERNAL";

class AppError extends Error {
  constructor(
    message: string,
    readonly code: ErrorCode,
    readonly status: number,
  ) {
    super(message);
    this.name = new.target.name;
  }
}

function toHttpError(error: unknown): { status: number; code: ErrorCode } {
  // TODO: error instanceof AppError 이면 그 status/code, 아니면 500/INTERNAL
  return { status: 500, code: "INTERNAL" };
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
assert.deepEqual(map(ok(21), (value) => value * 2), { ok: true, value: 42 }, "map 은 성공 값에 함수를 적용해야 합니다");
const failure: Result<number, string> = err("boom");
assert.equal(map(failure, (value) => value * 2), failure, "map 은 실패를 그대로 전달해야 합니다");

assert.deepEqual(flatMap(ok(2), (value) => ok(value + 1)), { ok: true, value: 3 }, "flatMap 은 Result 를 반환하는 함수를 이어야 합니다");
assert.equal(flatMap(failure, (value) => ok(value + 1)), failure, "flatMap 은 실패에서 함수를 호출하지 않아야 합니다");

assert.equal(unwrapOr(ok(5), 0), 5, "성공이면 값을 돌려줘야 합니다");
assert.equal(unwrapOr(err("x"), 0), 0, "실패면 fallback 을 돌려줘야 합니다");

const validId = asUserId("U-1001");
assert.equal(validId.ok, true, "U-1001 은 유효한 사용자 ID 입니다");
if (validId.ok) {
  assert.equal(validId.value, "U-1001", "검증된 값이 그대로 보존되어야 합니다");
}

const invalidId = asUserId("user-1");
assert.equal(invalidId.ok, false, "형식이 다른 ID 는 실패해야 합니다");
const shortId = asUserId("U-1");
assert.equal(shortId.ok, false, "숫자가 4자리 미만이면 실패해야 합니다");
const nonNumeric = asUserId("U-abcd");
assert.equal(nonNumeric.ok, false, "숫자가 아닌 ID 는 실패해야 합니다");

// @ts-expect-error — 브랜드가 없는 문자열은 UserId 자리에 넣을 수 없습니다
const raw: UserId = "U-1001";
void raw;

assert.deepEqual(toHttpError(new AppError("없음", "NOT_FOUND", 404)), { status: 404, code: "NOT_FOUND" }, "AppError 는 status/code 를 보존해야 합니다");
assert.deepEqual(toHttpError(new AppError("검증", "VALIDATION", 400)), { status: 400, code: "VALIDATION" }, "VALIDATION 도 매핑되어야 합니다");
assert.deepEqual(toHttpError(new Error("알 수 없음")), { status: 500, code: "INTERNAL" }, "일반 Error 는 500/INTERNAL 입니다");
assert.deepEqual(toHttpError("문자열"), { status: 500, code: "INTERNAL" }, "Error 가 아닌 값도 500/INTERNAL 입니다");

console.log("✅ 모든 테스트 통과!");
