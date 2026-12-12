// 타입 수준 계산: 튜플 길이, 추가, 연결, 덧셈
export {};

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type Length<T extends readonly unknown[]> = T["length"];
type Push<T extends readonly unknown[], U> = [...T, U];
type Concat<T extends readonly unknown[], U extends readonly unknown[]> = [...T, ...U];
type BuildTuple<N extends number, T extends unknown[] = []> = T["length"] extends N
  ? T
  : BuildTuple<N, [...T, unknown]>;
type Add<A extends number, B extends number> = [...BuildTuple<A>, ...BuildTuple<B>]["length"];

type _t1 = Expect<Equal<Length<[]>, 0>>;
type _t2 = Expect<Equal<Length<[string, number, boolean]>, 3>>;
type _t3 = Expect<Equal<Push<[1, 2], 3>, [1, 2, 3]>>;
type _t4 = Expect<Equal<Concat<[1, 2], [3, 4]>, [1, 2, 3, 4]>>;
type _t5 = Expect<Equal<Add<2, 3>, 5>>;
type _t6 = Expect<Equal<Add<0, 0>, 0>>;

const tuple = ["paid", "shipped", "cancelled"] as const;
const count: Length<typeof tuple> = 3;
const extended: Push<[1, 2], 3> = [1, 2, 3];
const combined: Concat<["a"], ["b", "c"]> = ["a", "b", "c"];
const total: Add<2, 3> = 5;

console.log("길이:", count);
console.log("추가:", extended);
console.log("연결:", combined);
console.log("덧셈:", total);

// 타입 수준 불리언 논리
type Not<B extends boolean> = B extends true ? false : true;
type And<A extends boolean, B extends boolean> = A extends true ? B : false;
type Or<A extends boolean, B extends boolean> = A extends true ? true : B;
type _t7 = Expect<Equal<Not<true>, false>>;
type _t8 = Expect<Equal<And<true, false>, false>>;
type _t9 = Expect<Equal<Or<false, true>, true>>;

// IsNever: never 는 빈 유니온이라 분배 결과가 never 가 되는 성질을 이용합니다.
type IsNever<T> = [T] extends [never] ? true : false;
type _t10 = Expect<Equal<IsNever<never>, true>>;
type _t11 = Expect<Equal<IsNever<string>, false>>;

// IsAny: any 는 1 & any 가 1 이 되는 특이한 성질로 판별합니다.
type IsAny<T> = 0 extends 1 & T ? true : false;
type _t12 = Expect<Equal<IsAny<any>, true>>;
type _t13 = Expect<Equal<IsAny<unknown>, false>>;

// UnionToIntersection: 함수 매개변수의 반공변 위치를 이용합니다.
type UnionToIntersection<U> = (U extends unknown ? (value: U) => void : never) extends (value: infer I) => void
  ? I
  : never;
type Combined = UnionToIntersection<{ a: string } | { b: number }>;
type _t14 = Expect<Equal<Combined, { a: string } & { b: number }>>;

const combinedValue: Combined = { a: "hello", b: 42 };
console.log("교집합:", combinedValue);

// 타입 수준 계산은 런타임 값을 만들지 않습니다. 아래 값은 타입을 확인하기 위한 예시입니다.
const neverCheck: IsNever<never> = true;
const anyCheck: IsAny<unknown> = false;
console.log("never:", neverCheck, "any:", anyCheck);
