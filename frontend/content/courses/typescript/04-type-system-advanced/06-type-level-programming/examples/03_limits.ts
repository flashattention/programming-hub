// 타입 성능과 가독성: 단순화, 깊이 제한, 오류 메시지
export {};

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type Order = {
  id: string;
  amount: number;
  customer: { id: string; name: string };
  items: Array<{ sku: string; quantity: number }>;
};

// Simplify: 교차 타입과 매핑 결과를 하나의 객체 모양으로 펼쳐 오류 메시지를 읽기 쉽게 만듭니다.
type Simplify<T> = { [K in keyof T]: T[K] } & {};
type User = { id: string } & { name: string };
type FlatUser = Simplify<User>;
type _t1 = Expect<Equal<FlatUser, { id: string; name: string }>>;
const user: FlatUser = { id: "U-1", name: "김민수" };
console.log("단순화된 타입:", user);

// Prettify 는 IDE 에서 타입을 펼쳐 보여 주는 용도로 자주 쓰입니다.
type Prettify<T> = { [K in keyof T]: T[K] } & {};

// 깊이 제한이 있는 DeepPartial: 재귀가 무한히 깊어지지 않도록 단계 수를 제한합니다.
type Decrement = { 5: 4; 4: 3; 3: 2; 2: 1; 1: 0; 0: 0 };
type DeepPartial<T, Depth extends 0 | 1 | 2 | 3 | 4 | 5 = 5> = Depth extends 0
  ? T
  : T extends readonly unknown[]
    ? T
    : T extends object
      ? { [K in keyof T]?: DeepPartial<T[K], Decrement[Depth]> }
      : T;

type OrderPatch = DeepPartial<Order>;
const patch: OrderPatch = { customer: { name: "김민수" }, items: [{ sku: "KB-01", quantity: 1 }] };
console.log("깊이 제한 패치:", patch.customer?.name, patch.items?.[0]?.sku);

// 키를 문자열로 좁혀 템플릿 리터럴과 함께 쓰기
type StringKey<T> = keyof T & string;
type OrderKey = StringKey<Order>;
const key: OrderKey = "amount";
// @ts-expect-error — number·symbol 키는 제외됩니다
const badKey: OrderKey = 0;
void badKey;
console.log("문자열 키:", key);

// 넓은 타입을 좁은 용도로 쓸 때는 명시적인 변환 타입을 둡니다.
type Brand<T, B extends string> = T & { readonly __brand: B };
type UserId = Brand<string, "UserId">;
function asUserId(value: string): UserId {
  if (!value.startsWith("U-")) throw new Error("사용자 ID 형식이 아닙니다");
  return value as UserId;
}
const userId = asUserId("U-1001");
console.log("브랜드 타입:", userId);

// 아래는 타입이 아니라 런타임에서 확인할 수 있는 값입니다.
const started = performance.now();
const values = Array.from({ length: 1000 }, (_, index) => index * 2);
const sum = values.reduce((acc, value) => acc + value, 0);
const elapsed = performance.now() - started;
console.log("런타임 작업:", sum, `${elapsed.toFixed(2)}ms`);

// 타입 수준 성능은 컴파일러 옵션으로 확인합니다.
// tsc --extendedDiagnostics  : 인스턴스화 수, 타입 생성 시간
// tsc --generateTrace trace   : 타입 검사 추적 파일 생성
// IDE 에서는 오류 메시지 길이와 자동 완성 속도를 관찰합니다.
