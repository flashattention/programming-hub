// package.json 의 exports 맵을 조건에 따라 해석하는 함수를 만듭니다.
//
// Node 와 TypeScript 는 exports 객체의 키 순서를 우선순위로 사용합니다.
// 이 예제는 그 규칙을 축소해 구현하고, 와일드카드 하위 경로까지 확인합니다.
import assert from "node:assert/strict";

type ExportTarget = string | ExportTarget[] | { [condition: string]: ExportTarget };
type ExportsMap = Record<string, ExportTarget>;

const pkg: ExportsMap = {
  ".": {
    types: "./dist/index.d.ts",
    import: "./dist/index.mjs",
    require: "./dist/index.cjs",
    default: "./dist/index.js",
  },
  "./schema": {
    types: "./dist/schema.d.ts",
    import: "./dist/schema.mjs",
  },
  "./features/*": {
    import: "./dist/features/*.mjs",
    require: "./dist/features/*.cjs",
  },
  "./package.json": "./package.json",
};

function resolveTarget(target: ExportTarget, conditions: string[], star?: string): string | null {
  if (typeof target === "string") {
    return star === undefined ? target : target.replaceAll("*", star);
  }
  if (Array.isArray(target)) {
    for (const candidate of target) {
      const resolved = resolveTarget(candidate, conditions, star);
      if (resolved) return resolved;
    }
    return null;
  }
  for (const key of Object.keys(target)) {
    if (key !== "default" && !conditions.includes(key)) continue;
    const resolved = resolveTarget(target[key] as ExportTarget, conditions, star);
    if (resolved) return resolved;
  }
  return null;
}

function resolveExport(map: ExportsMap, subpath: string, conditions: string[]): string | null {
  const exact = map[subpath];
  if (exact !== undefined) return resolveTarget(exact, conditions);

  for (const key of Object.keys(map)) {
    const starIndex = key.indexOf("*");
    if (starIndex < 0) continue;
    const prefix = key.slice(0, starIndex);
    const suffix = key.slice(starIndex + 1);
    if (!subpath.startsWith(prefix) || !subpath.endsWith(suffix)) continue;
    const star = subpath.slice(prefix.length, subpath.length - suffix.length);
    return resolveTarget(map[key] as ExportTarget, conditions, star);
  }
  return null;
}

const cases: { subpath: string; conditions: string[]; expected: string | null }[] = [
  { subpath: ".", conditions: ["types", "import"], expected: "./dist/index.d.ts" },
  { subpath: ".", conditions: ["import"], expected: "./dist/index.mjs" },
  { subpath: ".", conditions: ["require"], expected: "./dist/index.cjs" },
  { subpath: ".", conditions: ["require", "types"], expected: "./dist/index.d.ts" },
  { subpath: "./schema", conditions: ["import"], expected: "./dist/schema.mjs" },
  { subpath: "./features/orders", conditions: ["import"], expected: "./dist/features/orders.mjs" },
  { subpath: "./features/orders", conditions: ["require"], expected: "./dist/features/orders.cjs" },
  { subpath: "./features/orders", conditions: ["types"], expected: null },
  { subpath: "./package.json", conditions: ["import"], expected: "./package.json" },
  { subpath: "./missing", conditions: ["import"], expected: null },
];

for (const item of cases) {
  const actual = resolveExport(pkg, item.subpath, item.conditions);
  console.log(`${item.subpath} [${item.conditions.join(",")}] → ${actual ?? "(없음)"}`);
  assert.equal(actual, item.expected, `${item.subpath} 의 해석 결과가 다릅니다`);
}

// 조건 키의 순서가 우선순위입니다. types 가 import 보다 위에 있으면 types 가 먼저 선택됩니다.
const typesFirst = resolveExport(pkg, ".", ["import", "types"]);
assert.equal(typesFirst, "./dist/index.d.ts", "조건 배열 순서가 아니라 exports 객체 키 순서를 따릅니다");

// 배열 fallback: 첫 후보가 조건에 맞지 않으면 다음 후보를 시도합니다.
const withFallback: ExportsMap = {
  ".": [{ types: "./dist/index.d.ts" }, "./dist/fallback.js"],
};
assert.equal(resolveExport(withFallback, ".", ["import"]), "./dist/fallback.js");

console.log("✅ 모든 테스트 통과!");
