// 조건부 타입의 분배 법칙: 유니온이 어떻게 갈라지는가
export {};

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

// T 가 naked 타입 매개변수이면 유니온의 각 멤버에 조건이 따로 적용됩니다.
type ToArray<T> = T extends unknown ? T[] : never;
type _t1 = Expect<Equal<ToArray<string | number>, string[] | number[]>>;

type IsString<T> = T extends string ? true : false;
type _t2 = Expect<Equal<IsString<"a" | 1>, boolean>>;

// 대괄호로 감싸면 분배가 일어나지 않습니다.
type IsStringTuple<T> = [T] extends [string] ? true : false;
type _t3 = Expect<Equal<IsStringTuple<"a" | 1>, false>>;

// Exclude/Extract 는 분배 법칙으로 유니온에서 멤버를 걸러 냅니다.
type MyExclude<T, U> = T extends U ? never : T;
type MyExtract<T, U> = T extends U ? T : never;
type _t4 = Expect<Equal<MyExclude<"a" | "b" | "c", "a" | "c">, "b">>;
type _t5 = Expect<Equal<MyExtract<"a" | "b" | "c", "b" | "c">, "b" | "c">>;

// never 는 빈 유니온이므로 분배하면 never 가 됩니다.
type _t6 = Expect<Equal<ToArray<never>, never>>;

// any 는 조건의 두 갈래를 모두 돌려줍니다.
type _t7 = Expect<Equal<IsString<any>, boolean>>;

// unknown 은 반대로 어떤 타입에도 직접 대입할 수 없으므로 false 쪽으로 갑니다.
type _t8 = Expect<Equal<IsString<unknown>, false>>;

// 분배는 객체 유니온에도 적용됩니다.
type Wrap<T> = T extends unknown ? { value: T } : never;
type _t9 = Expect<Equal<Wrap<{ a: string } | { b: number }>, { value: { a: string } } | { value: { b: number } }>>;

// 조건부 타입은 타입 별칭뿐 아니라 함수 반환에도 쓸 수 있습니다.
function toArray<T>(value: T): ToArray<T> {
  return [value] as unknown as ToArray<T>;
}
console.log("toArray(1):", toArray(1));
console.log("toArray('a'):", toArray("a"));

// 분배를 의도하지 않았다면 [T] extends [...] 형태로 감싸는 습관이 중요합니다.
type IsExactlyString<T> = [T] extends [string] ? true : false;
const exact: IsExactlyString<string> = true;
const notExact: IsExactlyString<string | number> = false;
console.log("정확히 string:", exact, "유니온:", notExact);

// never 분배를 이용하면 "허용된 값만 남기는" 타입을 만들 수 있습니다.
type AllowedStatus = "paid" | "shipped" | "cancelled";
type ActiveStatus = MyExclude<AllowedStatus, "cancelled">;
const active: ActiveStatus = "shipped";
// @ts-expect-error — cancelled 는 제외되었습니다
const cancelled: ActiveStatus = "cancelled";
void cancelled;
console.log("활성 상태:", active);
