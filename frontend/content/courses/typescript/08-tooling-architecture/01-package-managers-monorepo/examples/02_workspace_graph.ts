// 워크스페이스 빌드 순서와 콘텐츠 해시 캐시를 계산합니다.
//
// Turborepo 같은 도구가 하는 일을 축소해 보여 줍니다.
// - 의존성 그래프를 위상 정렬해 라이브러리부터 빌드합니다.
// - 입력(소스 + 의존 패키지 해시 + lockfile)이 같으면 캐시를 재사용합니다.
import { createHash } from "node:crypto";
import assert from "node:assert/strict";

type Pkg = {
  name: string;
  dependencies: string[];
  files: Record<string, string>;
};

const packages: Pkg[] = [
  {
    name: "@shop/core",
    dependencies: [],
    files: { "src/money.ts": "export const format = (n: number) => `${n}원`;" },
  },
  {
    name: "@shop/ui",
    dependencies: ["@shop/core"],
    files: { "src/button.tsx": "export const Button = () => null;" },
  },
  {
    name: "@shop/web",
    dependencies: ["@shop/core", "@shop/ui"],
    files: { "src/page.tsx": "export const Page = () => null;" },
  },
  {
    name: "@shop/admin",
    dependencies: ["@shop/core"],
    files: { "src/dashboard.tsx": "export const Dashboard = () => null;" },
  },
];

const lockfile = '{"lockfileVersion":3,"packages":{"node_modules/zod":{"version":"4.6.7"}}}';

function buildOrder(items: Pkg[]): string[] {
  const byName = new Map(items.map((item) => [item.name, item]));
  const order: string[] = [];
  const state = new Map<string, "visiting" | "done">();

  const visit = (name: string, path: string[]): void => {
    const current = state.get(name);
    if (current === "done") return;
    if (current === "visiting") {
      throw new Error(`순환 의존성: ${[...path, name].join(" -> ")}`);
    }
    state.set(name, "visiting");
    const pkg = byName.get(name);
    if (!pkg) throw new Error(`알 수 없는 패키지: ${name}`);
    for (const dependency of [...pkg.dependencies].sort()) {
      visit(dependency, [...path, name]);
    }
    state.set(name, "done");
    order.push(name);
  };

  for (const item of [...items].sort((a, b) => a.name.localeCompare(b.name))) {
    visit(item.name, []);
  }
  return order;
}

function hash(value: string): string {
  return createHash("sha256").update(value).digest("hex").slice(0, 12);
}

function taskHashes(items: Pkg[], order: string[]): Map<string, string> {
  const byName = new Map(items.map((item) => [item.name, item]));
  const hashes = new Map<string, string>();
  for (const name of order) {
    const pkg = byName.get(name);
    if (!pkg) throw new Error(`알 수 없는 패키지: ${name}`);
    const source = Object.entries(pkg.files)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([file, content]) => `${file}\n${content}`)
      .join("\n");
    const dependencyHashes = pkg.dependencies
      .map((dependency) => `${dependency}:${hashes.get(dependency)}`)
      .join(",");
    hashes.set(name, hash([source, dependencyHashes, lockfile].join("|")));
  }
  return hashes;
}

function runBuild(items: Pkg[], previous: Map<string, string>): { hits: string[]; hashes: Map<string, string> } {
  const order = buildOrder(items);
  const hashes = taskHashes(items, order);
  const hits = order.filter((name) => previous.get(name) === hashes.get(name));
  console.log(`빌드 순서: ${order.join(" → ")}`);
  for (const name of order) {
    const status = previous.get(name) === hashes.get(name) ? "cache hit " : "cache miss";
    console.log(`  ${status} ${name} ${hashes.get(name)}`);
  }
  return { hits, hashes };
}

const first = runBuild(packages, new Map());
console.log(`첫 빌드 캐시 적중: ${first.hits.length}개 (모두 miss)`);
assert.equal(first.hits.length, 0);

const second = runBuild(packages, first.hashes);
console.log(`변경 없음 캐시 적중: ${second.hits.length}개`);
assert.deepEqual(second.hits.sort(), packages.map((pkg) => pkg.name).sort());

// ui 패키지만 수정하면 ui 와 그에 의존하는 web 만 다시 빌드합니다.
const changed = packages.map((pkg) =>
  pkg.name === "@shop/ui"
    ? { ...pkg, files: { ...pkg.files, "src/button.tsx": "export const Button = () => 'v2';" } }
    : pkg,
);
const third = runBuild(changed, second.hashes);
const missed = third.hits.length === packages.length ? [] : packages.map((p) => p.name).filter((name) => !third.hits.includes(name));
console.log(`ui 변경 후 다시 빌드: ${missed.join(", ")}`);

assert.deepEqual(missed.sort(), ["@shop/ui", "@shop/web"]);
assert.equal(third.hits.includes("@shop/core"), true, "core 는 변경이 없으므로 캐시를 재사용해야 합니다");
assert.equal(third.hits.includes("@shop/admin"), true, "admin 은 ui 에 의존하지 않으므로 캐시를 재사용해야 합니다");

console.log("✅ 모든 테스트 통과!");
