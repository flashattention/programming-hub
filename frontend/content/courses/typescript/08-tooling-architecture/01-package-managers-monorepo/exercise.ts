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

export function satisfiesRange(range: string, version: string): boolean {
  // TODO: 범위 연산자를 해석하세요.
  return false;
}

export function buildOrder(items: Pkg[]): string[] {
  // TODO: 위상 정렬을 구현하세요.
  return items.map((item) => item.name).sort();
}

export function affected(items: Pkg[], changedFiles: string[]): string[] {
  // TODO: 변경 파일에서 시작해 역방향 의존성을 따라가세요.
  return [];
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
