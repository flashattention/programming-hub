// 실습: 모노레포 의존성 도구 만들기
//
// 아래 세 함수를 완성하세요.
//
// 1. satisfiesRange(range, version)
//    - "^1.2.3": 1.2.3 이상 2.0.0 미만
//    - "~1.2.3": 1.2.3 이상 1.3.0 미만
//    - "^0.2.0": 0.2.0 이상 0.3.0 미만 (0.x 는 마이너가 고정)
//    - "workspace:*", "workspace:^": 항상 true
//    - 정확한 버전("1.2.3"): 같을 때만 true
//
// 2. buildOrder(packages)
//    - 내부 의존성을 먼저 빌드하는 순서를 돌려줍니다.
//    - 같은 깊이면 이름 오름차순으로 방문합니다.
//    - 순환이 있으면 "순환 의존성: A -> B -> A" 형태의 Error 를 던집니다.
//
// 3. affected(packages, changedFiles)
//    - 변경된 파일이 속한 패키지와 그 패키지에 (간접적으로) 의존하는 패키지를 돌려줍니다.
//    - 결과는 이름 오름차순입니다.

import assert from "node:assert/strict";

type Pkg = {
  name: string;
  version: string;
  dependencies: Record<string, string>;
  dirs: string[];
};

const packages: Pkg[] = [
  { name: "@shop/core", version: "1.4.2", dependencies: {}, dirs: ["packages/core"] },
  { name: "@shop/ui", version: "0.3.0", dependencies: { "@shop/core": "workspace:*" }, dirs: ["packages/ui"] },
  {
    name: "@shop/web",
    version: "0.1.0",
    dependencies: { "@shop/core": "^1.4.0", "@shop/ui": "workspace:*" },
    dirs: ["apps/web"],
  },
  { name: "@shop/admin", version: "0.1.0", dependencies: { "@shop/core": "^2.0.0" }, dirs: ["apps/admin"] },
  { name: "@shop/extra", version: "0.2.0", dependencies: {}, dirs: ["packages/extra"] },
];

function parseVersion(raw: string): [number, number, number] {
  const match = /^(\d+)\.(\d+)\.(\d+)/.exec(raw);
  if (!match) throw new Error(`버전을 해석할 수 없습니다: ${raw}`);
  return [Number(match[1]), Number(match[2]), Number(match[3])];
}

function compareVersion(a: string, b: string): number {
  const left = parseVersion(a);
  const right = parseVersion(b);
  return left[0] - right[0] || left[1] - right[1] || left[2] - right[2];
}

export function satisfiesRange(range: string, version: string): boolean {
  if (range.startsWith("workspace:")) {
    const inner = range.slice("workspace:".length);
    if (inner === "*" || inner === "^" || inner === "~") return true;
    return satisfiesRange(inner, version);
  }
  const match = /^([\^~]?)(\d+\.\d+\.\d+)$/.exec(range.trim());
  if (!match) throw new Error(`지원하지 않는 범위입니다: ${range}`);
  const operator = match[1];
  const target = match[2];
  const targetVersion = parseVersion(target);
  const current = parseVersion(version);
  const cmp = compareVersion(version, target);
  if (operator === "^") {
    if (targetVersion[0] > 0) return current[0] === targetVersion[0] && cmp >= 0;
    if (targetVersion[1] > 0) return current[0] === 0 && current[1] === targetVersion[1] && cmp >= 0;
    return cmp === 0;
  }
  if (operator === "~") {
    return current[0] === targetVersion[0] && current[1] === targetVersion[1] && cmp >= 0;
  }
  return cmp === 0;
}

export function buildOrder(items: Pkg[]): string[] {
  const byName = new Map(items.map((item) => [item.name, item]));
  const order: string[] = [];
  const state = new Map<string, "visiting" | "done">();

  const visit = (name: string, path: string[]): void => {
    const current = state.get(name);
    if (current === "done") return;
    if (current === "visiting") {
      throw new Error(`순환 의존성: ${[...path, name].join(" -> ")}`);
    }
    const pkg = byName.get(name);
    if (!pkg) throw new Error(`알 수 없는 패키지입니다: ${name}`);
    state.set(name, "visiting");
    for (const dependency of Object.keys(pkg.dependencies).sort()) {
      if (byName.has(dependency)) visit(dependency, [...path, name]);
    }
    state.set(name, "done");
    order.push(name);
  };

  for (const item of [...items].sort((a, b) => a.name.localeCompare(b.name))) {
    visit(item.name, []);
  }
  return order;
}

export function affected(items: Pkg[], changedFiles: string[]): string[] {
  const inPackage = (pkg: Pkg, file: string): boolean =>
    pkg.dirs.some((dir) => file === dir || file.startsWith(`${dir}/`));

  const queue = items.filter((pkg) => changedFiles.some((file) => inPackage(pkg, file))).map((pkg) => pkg.name);
  const result = new Set(queue);

  const dependents = new Map<string, string[]>();
  for (const pkg of items) {
    for (const dependency of Object.keys(pkg.dependencies)) {
      const list = dependents.get(dependency) ?? [];
      list.push(pkg.name);
      dependents.set(dependency, list);
    }
  }

  while (queue.length > 0) {
    const current = queue.shift();
    if (!current) break;
    for (const dependent of dependents.get(current) ?? []) {
      if (result.has(dependent)) continue;
      result.add(dependent);
      queue.push(dependent);
    }
  }
  return [...result].sort();
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
assert.equal(satisfiesRange("^1.2.3", "1.9.0"), true, "^1.2.3 은 1.x 의 1.9.0 을 허용합니다");
assert.equal(satisfiesRange("^1.2.3", "2.0.0"), false, "^1.2.3 은 2.0.0 을 허용하지 않습니다");
assert.equal(satisfiesRange("~1.2.3", "1.2.9"), true, "~1.2.3 은 1.2.x 를 허용합니다");
assert.equal(satisfiesRange("~1.2.3", "1.3.0"), false, "~1.2.3 은 1.3.0 을 허용하지 않습니다");
assert.equal(satisfiesRange("^0.2.0", "0.2.5"), true, "0.x 에서 ^0.2.0 은 0.2.x 를 허용합니다");
assert.equal(satisfiesRange("^0.2.0", "0.3.0"), false, "0.x 에서 ^0.2.0 은 0.3.0 을 허용하지 않습니다");
assert.equal(satisfiesRange("workspace:*", "1.4.2"), true, "workspace:* 는 로컬 버전을 그대로 씁니다");
assert.equal(satisfiesRange("1.4.2", "1.4.2"), true, "정확한 버전은 같을 때만 true 입니다");
assert.equal(satisfiesRange("^2.0.0", "1.4.2"), false, "@shop/admin 의 범위는 core 1.4.2 를 만족하지 않습니다");

const order = buildOrder(packages);
assert.equal(order.length, packages.length, "모든 패키지가 빌드 순서에 포함되어야 합니다");
assert.ok(order.indexOf("@shop/core") < order.indexOf("@shop/ui"), "core 를 ui 보다 먼저 빌드해야 합니다");
assert.ok(order.indexOf("@shop/ui") < order.indexOf("@shop/web"), "ui 를 web 보다 먼저 빌드해야 합니다");

const cyclic: Pkg[] = [
  { name: "a", version: "1.0.0", dependencies: { b: "*" }, dirs: [] },
  { name: "b", version: "1.0.0", dependencies: { a: "*" }, dirs: [] },
];
assert.throws(() => buildOrder(cyclic), /순환 의존성/, "순환 의존성은 Error 로 알려야 합니다");

assert.deepEqual(
  affected(packages, ["packages/core/src/money.ts"]),
  ["@shop/admin", "@shop/core", "@shop/ui", "@shop/web"],
  "core 변경은 core 에 의존하는 모든 패키지에 영향을 줍니다",
);
assert.deepEqual(
  affected(packages, ["packages/ui/src/button.tsx"]),
  ["@shop/ui", "@shop/web"],
  "ui 변경은 ui 와 web 에만 영향을 줍니다",
);
assert.deepEqual(
  affected(packages, ["packages/extra/README.md"]),
  ["@shop/extra"],
  "의존받지 않는 패키지는 자기 자신만 영향받습니다",
);

console.log("✅ 모든 테스트 통과!");
