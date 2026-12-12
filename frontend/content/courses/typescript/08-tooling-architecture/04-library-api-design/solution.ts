// 실습: 공개 API 변경을 분류하고 다음 버전을 계산하기
//
// `diffApi(before, after)` 와 `bumpVersion(version, changes)` 를 완성하세요.
//
// diffApi 규칙
// - after 에 없는 export → kind "removed", breaking true
// - before 에 없는 export → kind "added", breaking false
// - kind 또는 signature 가 달라짐 → kind "changed", breaking true
// - 결과는 name 오름차순으로 정렬
//
// bumpVersion 규칙 (semver)
// - breaking 이 하나라도 있으면 메이저 증가 (단, 현재 메이저가 0이면 마이너 증가)
// - breaking 은 없고 added 가 있으면 마이너 증가
// - 그 외에는 패치 증가
// - 예: 1.4.2 + breaking → 2.0.0 / 0.4.3 + breaking → 0.5.0
//        2.0.0 + added → 2.1.0 / 2.1.0 + 변경 없음 → 2.1.1

import assert from "node:assert/strict";

type ApiEntry = { kind: "function" | "const" | "type" | "class"; signature: string };
type ApiSurface = Record<string, ApiEntry>;
type Change = { name: string; kind: "removed" | "added" | "changed"; breaking: boolean };

const before: ApiSurface = {
  Order: { kind: "class", signature: "interface" },
  createOrder: { kind: "function", signature: "(customerId: string, amount: number) => Order" },
  formatPrice: { kind: "function", signature: "(amount: number) => string" },
  DEFAULT_CURRENCY: { kind: "const", signature: '"KRW"' },
};

const after: ApiSurface = {
  Order: { kind: "class", signature: "interface" },
  createOrder: { kind: "function", signature: "(customerId: string, amount: number, currency: string) => Order" },
  formatCurrency: { kind: "function", signature: "(amount: number, currency: string) => string" },
  DEFAULT_CURRENCY: { kind: "const", signature: '"KRW"' },
};

export function diffApi(previous: ApiSurface, next: ApiSurface): Change[] {
  const names = [...new Set([...Object.keys(previous), ...Object.keys(next)])].sort();
  const changes: Change[] = [];
  for (const name of names) {
    const oldEntry = previous[name];
    const newEntry = next[name];
    if (!newEntry) {
      changes.push({ name, kind: "removed", breaking: true });
    } else if (!oldEntry) {
      changes.push({ name, kind: "added", breaking: false });
    } else if (oldEntry.kind !== newEntry.kind || oldEntry.signature !== newEntry.signature) {
      changes.push({ name, kind: "changed", breaking: true });
    }
  }
  return changes;
}

export function bumpVersion(version: string, changes: Change[]): string {
  const match = /^(\d+)\.(\d+)\.(\d+)$/.exec(version);
  if (!match) throw new Error(`버전 형식이 아닙니다: ${version}`);
  const major = Number(match[1]);
  const minor = Number(match[2]);
  const patch = Number(match[3]);
  if (changes.some((change) => change.breaking)) {
    return major === 0 ? `0.${minor + 1}.0` : `${major + 1}.0.0`;
  }
  if (changes.some((change) => change.kind === "added")) {
    return `${major}.${minor + 1}.0`;
  }
  return `${major}.${minor}.${patch + 1}`;
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const changes = diffApi(before, after);
assert.deepEqual(changes.map((change) => change.name), ["createOrder", "formatCurrency", "formatPrice"]);
assert.equal(changes.find((change) => change.name === "createOrder")?.kind, "changed");
assert.equal(changes.find((change) => change.name === "createOrder")?.breaking, true);
assert.equal(changes.find((change) => change.name === "formatPrice")?.kind, "removed");
assert.equal(changes.find((change) => change.name === "formatPrice")?.breaking, true);
assert.equal(changes.find((change) => change.name === "formatCurrency")?.kind, "added");
assert.equal(changes.find((change) => change.name === "formatCurrency")?.breaking, false);

assert.deepEqual(diffApi(after, after), [], "같은 API 는 변경이 없어야 합니다");
assert.equal(bumpVersion("1.4.2", changes), "2.0.0", "breaking 은 메이저를 올립니다");
assert.equal(bumpVersion("0.4.3", changes), "0.5.0", "0.x 에서 breaking 은 마이너를 올립니다");

const added: Change[] = [{ name: "cancelOrder", kind: "added", breaking: false }];
assert.equal(bumpVersion("2.0.0", added), "2.1.0", "추가만 있으면 마이너를 올립니다");
assert.equal(bumpVersion("2.1.0", []), "2.1.1", "변경이 없으면 패치를 올립니다");

const kindChanged: ApiSurface = {
  ...after,
  DEFAULT_CURRENCY: { kind: "function", signature: "() => string" },
};
assert.equal(
  diffApi(after, kindChanged).find((change) => change.name === "DEFAULT_CURRENCY")?.breaking,
  true,
  "종류가 바뀌면 breaking 입니다",
);

console.log("✅ 모든 테스트 통과!");
