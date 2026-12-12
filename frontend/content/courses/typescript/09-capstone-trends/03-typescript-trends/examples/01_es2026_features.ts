// ECMAScript 2026 의 새 기능을 실행 환경에서 감지하고, 없으면 폴백을 씁니다.
//
// 2026년 6월 확정된 ES2026 에는 Array.fromAsync, Error.isError,
// Math.sumPrecise, Uint8Array base64/hex, Map.getOrInsert 등이 포함됩니다.
// Node 22 샌드박스는 일부만 지원하므로 기능 감지가 필요합니다.
import assert from "node:assert/strict";

const has = (value: unknown): boolean => typeof value === "function";

const nativeFromAsync = (Array as unknown as {
  fromAsync?: <T>(iterable: AsyncIterable<T>) => Promise<T[]>;
}).fromAsync;

const nativeIsError = (Error as unknown as { isError?: (value: unknown) => boolean }).isError;
const nativeSumPrecise = (Math as unknown as { sumPrecise?: (values: Iterable<number>) => number }).sumPrecise;

type Uint8Extras = {
  toBase64?: () => string;
  toHex?: () => string;
};
type Uint8Statics = {
  fromBase64?: (value: string) => Uint8Array;
  fromHex?: (value: string) => Uint8Array;
};

const nativeToBase64 = (bytes: Uint8Array): string | undefined =>
  (bytes as unknown as Uint8Extras).toBase64?.call(bytes);
const nativeToHex = (bytes: Uint8Array): string | undefined =>
  (bytes as unknown as Uint8Extras).toHex?.call(bytes);
const nativeFromBase64 = (Uint8Array as unknown as Uint8Statics).fromBase64;
const nativeFromHex = (Uint8Array as unknown as Uint8Statics).fromHex;

const nativeGetOrInsert = (map: Map<string, number>): boolean =>
  has((map as unknown as { getOrInsert?: unknown }).getOrInsert);

// ---- 폴백 구현
async function fromAsync<T>(iterable: AsyncIterable<T>): Promise<T[]> {
  if (nativeFromAsync) return nativeFromAsync(iterable);
  const result: T[] = [];
  for await (const item of iterable) result.push(item);
  return result;
}

function isError(value: unknown): boolean {
  if (nativeIsError) return nativeIsError(value);
  return value instanceof Error;
}

function sumPrecise(values: Iterable<number>): number {
  if (nativeSumPrecise) return nativeSumPrecise(values);
  // Neumaier 보상 합: 큰 값과 작은 값이 섞여도 정밀도를 유지합니다.
  let sum = 0;
  let compensation = 0;
  for (const value of values) {
    const next = sum + value;
    if (Math.abs(sum) >= Math.abs(value)) compensation += sum - next + value;
    else compensation += value - next + sum;
    sum = next;
  }
  return sum + compensation;
}

function toBase64(bytes: Uint8Array): string {
  return nativeToBase64(bytes) ?? Buffer.from(bytes).toString("base64");
}

function fromBase64(value: string): Uint8Array {
  return nativeFromBase64 ? nativeFromBase64(value) : new Uint8Array(Buffer.from(value, "base64"));
}

function toHex(bytes: Uint8Array): string {
  return nativeToHex(bytes) ?? Buffer.from(bytes).toString("hex");
}

function fromHex(value: string): Uint8Array {
  return nativeFromHex ? nativeFromHex(value) : new Uint8Array(Buffer.from(value, "hex"));
}

function getOrInsert(map: Map<string, number>, key: string, fallback: number): number {
  const native = (map as unknown as { getOrInsert?: (key: string, value: number) => number }).getOrInsert;
  if (native) return native.call(map, key, fallback);
  const current = map.get(key);
  if (current !== undefined) return current;
  map.set(key, fallback);
  return fallback;
}

const samples = new Uint8Array([104, 105]);
console.log("기능 지원 현황:");
console.log(`  Array.fromAsync: ${has(nativeFromAsync)}`);
console.log(`  Error.isError: ${has(nativeIsError)}`);
console.log(`  Math.sumPrecise: ${has(nativeSumPrecise)}`);
console.log(`  Uint8Array.toBase64: ${typeof (samples as unknown as Uint8Extras).toBase64 === "function"}`);
console.log(`  Uint8Array.toHex: ${typeof (samples as unknown as Uint8Extras).toHex === "function"}`);
console.log(`  Map.getOrInsert: ${nativeGetOrInsert(new Map())}`);

async function* numbers(): AsyncIterable<number> {
  yield 1;
  yield 2;
  yield 3;
}

const collected = await fromAsync(numbers());
console.log("fromAsync:", collected);
assert.deepEqual(collected, [1, 2, 3]);

assert.equal(isError(new Error("x")), true);
assert.equal(isError({ message: "x" }), false);

// 부동소수점 합에서는 0 이 되지만, 보상 합은 1 을 유지합니다.
const naive = [1e17, 1, -1e17].reduce((sum, value) => sum + value, 0);
const precise = sumPrecise([1e17, 1, -1e17]);
console.log("naive sum:", naive, "precise sum:", precise);
assert.equal(naive, 0);
assert.equal(precise, 1);

assert.equal(toBase64(samples), "aGk=");
assert.equal(toHex(samples), "6869");
assert.deepEqual([...fromBase64("aGk=")], [104, 105]);
assert.deepEqual([...fromHex("6869")], [104, 105]);

const counts = new Map<string, number>([["paid", 3]]);
assert.equal(getOrInsert(counts, "paid", 0), 3);
assert.equal(getOrInsert(counts, "shipped", 5), 5);
assert.equal(counts.get("shipped"), 5);

console.log("✅ 모든 테스트 통과!");
