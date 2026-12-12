// 라이브러리의 공개 API 표면을 추출하고 두 버전을 비교합니다.
//
// 실제 도구는 TypeScript AST 나 API Extractor 를 쓰지만, 여기서는
// 한 줄짜리 export 선언을 읽는 축소 파서로 breaking change 판단을 연습합니다.
import assert from "node:assert/strict";

type ApiEntry = { kind: "function" | "const" | "type" | "class"; signature: string };
type ApiSurface = Record<string, ApiEntry>;
type Change = { name: string; kind: "removed" | "added" | "changed"; breaking: boolean; detail: string };

function normalizeParams(params: string): string {
  return params
    .split(",")
    .map((param) => param.trim().replace(/\s+/g, " "))
    .filter(Boolean)
    .join(", ");
}

function parseApi(source: string): ApiSurface {
  const api: ApiSurface = {};
  for (const raw of source.split("\n")) {
    const line = raw.trim();

    const fn = /^export\s+(?:async\s+)?function\s+(\w+)\s*(?:<[^>]*>)?\s*\(([^)]*)\)\s*:\s*([^{]+)\{/.exec(line);
    if (fn) {
      api[fn[1]] = { kind: "function", signature: `(${normalizeParams(fn[2])}) => ${fn[3].trim()}` };
      continue;
    }

    const constant = /^export\s+const\s+(\w+)\s*:\s*([^=]+)=/.exec(line);
    if (constant) {
      api[constant[1]] = { kind: "const", signature: constant[2].trim() };
      continue;
    }

    const alias = /^export\s+type\s+(\w+)\s*=\s*(.+);/.exec(line);
    if (alias) {
      api[alias[1]] = { kind: "type", signature: alias[2].trim() };
      continue;
    }

    const iface = /^export\s+interface\s+(\w+)/.exec(line);
    if (iface) {
      api[iface[1]] = { kind: "class", signature: "interface" };
      continue;
    }

    const cls = /^export\s+class\s+(\w+)/.exec(line);
    if (cls) {
      api[cls[1]] = { kind: "class", signature: "class" };
    }
  }
  return api;
}

function diffApi(before: ApiSurface, after: ApiSurface): Change[] {
  const names = [...new Set([...Object.keys(before), ...Object.keys(after)])].sort();
  const changes: Change[] = [];
  for (const name of names) {
    const oldEntry = before[name];
    const newEntry = after[name];
    if (!newEntry) {
      changes.push({ name, kind: "removed", breaking: true, detail: "공개 export 가 제거됨" });
    } else if (!oldEntry) {
      changes.push({ name, kind: "added", breaking: false, detail: "새 export 추가" });
    } else if (oldEntry.kind !== newEntry.kind || oldEntry.signature !== newEntry.signature) {
      changes.push({
        name,
        kind: "changed",
        breaking: true,
        detail: `${oldEntry.signature} → ${newEntry.signature}`,
      });
    }
  }
  return changes;
}

function semverBump(version: string, changes: Change[]): string {
  const match = /^(\d+)\.(\d+)\.(\d+)$/.exec(version);
  if (!match) throw new Error(`버전 형식이 아닙니다: ${version}`);
  const [major, minor, patch] = [Number(match[1]), Number(match[2]), Number(match[3])];
  const breaking = changes.some((change) => change.breaking);
  const added = changes.some((change) => change.kind === "added");
  if (breaking) return major === 0 ? `0.${minor + 1}.0` : `${major + 1}.0.0`;
  if (added) return `${major}.${minor + 1}.0`;
  return `${major}.${minor}.${patch + 1}`;
}

const v1 = `
export interface Order { id: string; amount: number }
export type OrderStatus = "paid" | "shipped";
export function createOrder(customerId: string, amount: number): Order { return {} as Order; }
export function formatPrice(amount: number): string { return String(amount); }
export const DEFAULT_CURRENCY: "KRW" = "KRW";
`;

const v2 = `
export interface Order { id: string; amount: number }
export type OrderStatus = "paid" | "shipped";
export function createOrder(customerId: string, amount: number, currency: string): Order { return {} as Order; }
export function formatCurrency(amount: number, currency: string): string { return String(amount); }
export const DEFAULT_CURRENCY: "KRW" = "KRW";
`;

const v3 = `
export interface Order { id: string; amount: number }
export type OrderStatus = "paid" | "shipped";
export function createOrder(customerId: string, amount: number, currency: string): Order { return {} as Order; }
export function formatCurrency(amount: number, currency: string): string { return String(amount); }
export const DEFAULT_CURRENCY: "KRW" = "KRW";
export function cancelOrder(id: string): void {}
`;

const api1 = parseApi(v1);
const api2 = parseApi(v2);
const api3 = parseApi(v3);

console.log("v1 공개 API:", Object.keys(api1).sort());
assert.deepEqual(Object.keys(api1).sort(), ["DEFAULT_CURRENCY", "Order", "OrderStatus", "createOrder", "formatPrice"]);

const first = diffApi(api1, api2);
console.log("v1 → v2 변경:");
for (const change of first) {
  console.log(`  ${change.kind.padEnd(7)} ${change.name}: ${change.detail} (${change.breaking ? "breaking" : "non-breaking"})`);
}
assert.equal(first.some((change) => change.name === "formatPrice" && change.kind === "removed"), true);
assert.equal(first.some((change) => change.name === "createOrder" && change.breaking), true);
assert.equal(first.some((change) => change.name === "formatCurrency" && !change.breaking), true);
assert.equal(semverBump("1.4.2", first), "2.0.0");

const second = diffApi(api2, api3);
console.log("v2 → v3 변경:", second);
assert.deepEqual(second.map((change) => change.kind), ["added"]);
assert.equal(semverBump("2.0.0", second), "2.1.0");

assert.deepEqual(diffApi(api2, api2), []);
assert.equal(semverBump("2.1.0", []), "2.1.1");

// 0.x 버전에서는 breaking change 를 마이너로 올리는 관례가 널리 쓰입니다.
assert.equal(semverBump("0.4.3", first), "0.5.0");

console.log("✅ 모든 테스트 통과!");
