// 실습: 타입 수준 계산
//
// 아래 여섯 타입을 구현하세요.
//
// 1. Length<T>    — 튜플/배열 타입의 길이를 숫자 리터럴로.
// 2. Push<T, U>   — 튜플 끝에 U 를 추가한 튜플.
// 3. Concat<T, U> — 두 튜플을 이어 붙인 튜플.
// 4. BuildTuple<N> — 길이가 N 인 unknown 튜플을 만드는 재귀 타입.
// 5. Add<A, B>    — 두 숫자 리터럴의 합을 튜플 길이로 계산.
// 6. IsNever<T>   — T 가 never 인지 판별하는 타입.
//
// 힌트: 1 은 T["length"], 2~3 은 스프레드, 4 는 누적 튜플과 T["length"] extends N,
//       5 는 [...BuildTuple<A>, ...BuildTuple<B>]["length"], 6 은 [T] extends [never].

import assert from "node:assert/strict";

// TODO: T["length"]
type Length<T extends readonly unknown[]> = any;

// TODO: [...T, U]
type Push<T extends readonly unknown[], U> = any;

// TODO: [...T, ...U]
type Concat<T extends readonly unknown[], U extends readonly unknown[]> = any;

// TODO: 누적 튜플 T 의 길이가 N 이 될 때까지 [...T, unknown] 을 재귀
type BuildTuple<N extends number, T extends unknown[] = []> = any;

// TODO: 두 튜플을 합친 길이
type Add<A extends number, B extends number> = any;

// TODO: [T] extends [never] ? true : false
type IsNever<T> = any;

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type _t1 = Expect<Equal<Length<[]>, 0>>;
type _t2 = Expect<Equal<Length<readonly [string, number]>, 2>>;
type _t3 = Expect<Equal<Push<[1, 2], 3>, [1, 2, 3]>>;
type _t4 = Expect<Equal<Concat<[1, 2], [3, 4]>, [1, 2, 3, 4]>>;
type _t5 = Expect<Equal<BuildTuple<3>, [unknown, unknown, unknown]>>;
type _t6 = Expect<Equal<Add<2, 3>, 5>>;
type _t7 = Expect<Equal<Add<0, 4>, 4>>;
type _t8 = Expect<Equal<IsNever<never>, true>>;
type _t9 = Expect<Equal<IsNever<undefined>, false>>;

const tuple = [10, 20, 30] as const;
const length: Length<typeof tuple> = 3;
assert.equal(length, 3, "Length<[10, 20, 30]> 는 3 이어야 합니다");

const pushed: Push<[1, 2], 3> = [1, 2, 3];
assert.deepEqual(pushed, [1, 2, 3], "Push 는 끝에 요소를 추가해야 합니다");

const concatenated: Concat<[1, 2], [3, 4]> = [1, 2, 3, 4];
assert.deepEqual(concatenated, [1, 2, 3, 4], "Concat 은 두 튜플을 이어야 합니다");

const built: BuildTuple<3> = [undefined, undefined, undefined];
assert.equal(built.length, 3, "BuildTuple<3> 은 길이 3 이어야 합니다");

const sum: Add<2, 3> = 5;
assert.equal(sum, 5, "Add<2, 3> 은 5 여야 합니다");

const noValue: IsNever<never> = true;
const someValue: IsNever<string> = false;
assert.equal(noValue, true, "IsNever<never> 는 true 입니다");
assert.equal(someValue, false, "IsNever<string> 는 false 입니다");

// @ts-expect-error — Add<2, 3> 은 5 이므로 6 을 넣을 수 없습니다
const wrongSum: Add<2, 3> = 6;
void wrongSum;

console.log("✅ 모든 테스트 통과!");
