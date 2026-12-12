// Result 패턴: 예상된 실패를 값으로 다루기
export {};

type Result<T, E> = { ok: true; value: T } | { ok: false; error: E };

function ok<T>(value: T): Result<T, never> {
  return { ok: true, value };
}
function err<E>(error: E): Result<never, E> {
  return { ok: false, error };
}
function map<T, U, E>(result: Result<T, E>, fn: (value: T) => U): Result<U, E> {
  return result.ok ? ok(fn(result.value)) : result;
}
function flatMap<T, U, E>(result: Result<T, E>, fn: (value: T) => Result<U, E>): Result<U, E> {
  return result.ok ? fn(result.value) : result;
}
function unwrapOr<T, E>(result: Result<T, E>, fallback: T): T {
  return result.ok ? result.value : fallback;
}
function match<T, E, R>(result: Result<T, E>, onOk: (value: T) => R, onErr: (error: E) => R): R {
  return result.ok ? onOk(result.value) : onErr(result.error);
}

type QuantityError = "not_a_number" | "not_integer" | "negative" | "too_many";

function parseQuantity(input: string): Result<number, QuantityError> {
  if (input.trim() === "") return err("not_a_number");
  const value = Number(input);
  if (!Number.isFinite(value)) return err("not_a_number");
  if (!Number.isInteger(value)) return err("not_integer");
  if (value < 0) return err("negative");
  return ok(value);
}

const parsed = parseQuantity("21");
console.log("파싱:", match(parsed, (value) => `${value}개`, (error) => `오류: ${error}`));

const doubled = map(parsed, (value) => value * 2);
console.log("두 배:", doubled);

const checked = flatMap(parseQuantity("50"), (quantity) =>
  quantity > 30 ? err("too_many" as const) : ok(quantity),
);
console.log("수량 제한:", checked);

console.log("기본값:", unwrapOr(parseQuantity("-3"), 1));

for (const input of ["21", "3.5", "-2", "abc", "0"]) {
  const result = parseQuantity(input);
  console.log(`parseQuantity(${JSON.stringify(input)}) =`, result);
}

// 비동기 작업도 Result 로 감싸면 실패를 값으로 다룰 수 있습니다.
async function loadStock(sku: string): Promise<Result<number, "not_found" | "timeout">> {
  if (sku === "XX-0000") return err("not_found");
  if (sku === "SLOW-1") return err("timeout");
  return ok(sku.startsWith("KB-") ? 12 : 3);
}

console.log("재고:", await loadStock("KB-0087"));
console.log("없는 상품:", await loadStock("XX-0000"));

// Result 를 모으면 실패를 모을 수도 있습니다.
function combine(results: Result<number, string>[]): Result<number[], string[]> {
  const values: number[] = [];
  const errors: string[] = [];
  for (const result of results) {
    if (result.ok) values.push(result.value);
    else errors.push(result.error);
  }
  return errors.length > 0 ? err(errors) : ok(values);
}

console.log("조합 성공:", combine([ok(1), ok(2)]));
console.log("조합 실패:", combine([ok(1), err("a"), err("b")]));

// @ts-expect-error — Result<number, ...> 의 value 는 ok 로 좁혀야 접근할 수 있습니다
parsed.value;
