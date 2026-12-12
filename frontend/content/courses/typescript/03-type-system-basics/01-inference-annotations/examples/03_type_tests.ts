// 타입 테스트 읽기: 이 모듈의 과제는 이런 테스트를 "타입 검사 통과"로 채점합니다.
// 지금은 모든 테스트가 통과하므로 그대로 실행하면 성공합니다.
//
// 직접 실패를 만들어 보세요 (실험 후 되돌리기):
//   A) 아래 ORDER_STATUSES 의 `as const` 를 지우고 실행 → TS2344: Type 'false' does not satisfy the constraint 'true'.
//   B) RETRY 의 `as const` 를 지우고 실행        → TS2578: Unused '@ts-expect-error' directive.
//      (maxAttempts 가 number 로 넓혀져 _t2 의 TS2344 도 함께 납니다)
export {};

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends (<T>() => T extends Y ? 1 : 2) ? true : false;
type Expect<T extends true> = T;

const ORDER_STATUSES = ["pending", "paid", "shipped"] as const;
type OrderStatus = (typeof ORDER_STATUSES)[number];

const RETRY = { maxAttempts: 3, backoff: "exponential" } as const;

// --- Expect<Equal<…>>: 두 타입이 "정확히" 같아야 통과 ---
type _t1 = Expect<Equal<OrderStatus, "pending" | "paid" | "shipped">>;
type _t2 = Expect<Equal<typeof RETRY.maxAttempts, 3>>;

// Equal 은 "들어갈 수 있다"가 아니라 "똑같다"를 봅니다.
// "paid" 는 string 에 들어갈 수 있지만 같은 타입은 아니므로 false 입니다.
type _t3 = Expect<Equal<Equal<"paid", string>, false>>;

// --- @ts-expect-error: 다음 줄이 "오류여야" 통과 ---
// @ts-expect-error  RETRY 는 읽기 전용이어야 합니다
RETRY.maxAttempts = 5;

// 실행 중 검사는 평소처럼 assert 로 합니다.
import assert from "node:assert/strict";
assert.equal(ORDER_STATUSES.length, 3);
// 주의: RETRY.maxAttempts = 5 는 타입에서만 막혔습니다. as const 는 실행 중에 객체를 얼리지 않으므로
// 위 줄은 실제로 실행되어 값이 5 로 바뀌어 있습니다.
console.log("RETRY.maxAttempts =", RETRY.maxAttempts, "(as const 는 타입만 막고 실행은 막지 않습니다)");
console.log("모든 타입 테스트 통과 — 타입 검사를 통과했기 때문에 이 줄이 실행됩니다.");
