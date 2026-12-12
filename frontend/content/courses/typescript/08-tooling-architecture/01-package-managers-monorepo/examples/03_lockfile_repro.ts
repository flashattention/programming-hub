// lockfile 이 "재현 가능한 설치"를 보장하는지 검사합니다.
//
// package.json 의 범위와 lockfile 의 실제 해석 결과를 비교하고,
// npm ci / pnpm --frozen-lockfile 이 실패해야 하는 상황을 재현합니다.
import assert from "node:assert/strict";

type Manifest = { dependencies: Record<string, string> };
type LockEntry = { version: string; integrity: string; resolved: string };
type Lockfile = { lockfileVersion: number; packages: Record<string, LockEntry> };

function parseVersion(raw: string): [number, number, number] {
  const match = /^(\d+)\.(\d+)\.(\d+)/.exec(raw);
  if (!match) throw new Error(`잘못된 버전: ${raw}`);
  return [Number(match[1]), Number(match[2]), Number(match[3])];
}

function cmp(a: string, b: string): number {
  const left = parseVersion(a);
  const right = parseVersion(b);
  return left[0] - right[0] || left[1] - right[1] || left[2] - right[2];
}

function satisfies(range: string, version: string): boolean {
  if (range === "*" || range === "latest") return true;
  const match = /^([\^~]?)(\d+\.\d+\.\d+)$/.exec(range);
  if (!match) throw new Error(`지원하지 않는 범위: ${range}`);
  const operator = match[1];
  const target = parseVersion(match[2]);
  const current = parseVersion(version);
  if (operator === "^") {
    if (target[0] > 0) return current[0] === target[0] && cmp(version, match[2]) >= 0;
    if (target[1] > 0) return current[0] === 0 && current[1] === target[1] && cmp(version, match[2]) >= 0;
    return cmp(version, match[2]) === 0;
  }
  if (operator === "~") return current[0] === target[0] && current[1] === target[1] && cmp(version, match[2]) >= 0;
  return cmp(version, match[2]) === 0;
}

function verifyLockfile(manifest: Manifest, lockfile: Lockfile): string[] {
  const issues: string[] = [];
  if (lockfile.lockfileVersion < 2) {
    issues.push(`lockfileVersion ${lockfile.lockfileVersion}: 너무 오래되어 해석 결과를 신뢰할 수 없습니다`);
  }
  for (const [name, range] of Object.entries(manifest.dependencies)) {
    if (range === "latest" || range === "*") {
      issues.push(`${name}: "${range}" 범위는 설치 시점마다 결과가 달라질 수 있습니다`);
    }
    const entry = lockfile.packages[`node_modules/${name}`];
    if (!entry) {
      issues.push(`${name}: lockfile 에 항목이 없습니다 (npm ci 가 실패합니다)`);
      continue;
    }
    if (!entry.integrity.startsWith("sha512-")) {
      issues.push(`${name}: integrity 가 없거나 약한 해시입니다`);
    }
    if (!satisfies(range, entry.version)) {
      issues.push(`${name}: lockfile ${entry.version} 이 package.json 범위 ${range} 를 만족하지 않습니다`);
    }
  }
  return issues;
}

const manifest: Manifest = {
  dependencies: { zod: "^4.6.0", react: "^19.0.0" },
};

const good: Lockfile = {
  lockfileVersion: 3,
  packages: {
    "node_modules/zod": {
      version: "4.6.7",
      integrity: "sha512-zod-demo",
      resolved: "https://registry.npmjs.org/zod/-/zod-4.6.7.tgz",
    },
    "node_modules/react": {
      version: "19.2.0",
      integrity: "sha512-react-demo",
      resolved: "https://registry.npmjs.org/react/-/react-19.2.0.tgz",
    },
  },
};

console.log("정상 lockfile 문제:", verifyLockfile(manifest, good));
assert.deepEqual(verifyLockfile(manifest, good), [], "정상 lockfile 은 문제가 없어야 합니다");

// lockfile 에 react 가 빠진 상태: package.json 만 커밋하고 lockfile 을 잊은 경우입니다.
const missing: Lockfile = {
  ...good,
  packages: { "node_modules/zod": good.packages["node_modules/zod"]! },
};
const missingIssues = verifyLockfile(manifest, missing);
console.log("react 누락:", missingIssues);
assert.equal(missingIssues.some((issue) => issue.startsWith("react: lockfile 에 항목이 없습니다")), true);

// lockfile 이 오래된 버전을 고정한 상태: 범위를 올렸지만 설치본을 갱신하지 않았습니다.
const stale: Lockfile = {
  ...good,
  packages: {
    ...good.packages,
    "node_modules/react": { ...good.packages["node_modules/react"]!, version: "18.3.1" },
  },
};
const staleIssues = verifyLockfile(manifest, stale);
console.log("오래된 react:", staleIssues);
assert.equal(staleIssues.some((issue) => issue.includes("범위 ^19.0.0 를 만족하지 않습니다")), true);

// latest 범위는 lockfile 이 있어도 "다음 설치"가 달라질 수 있습니다.
const floating: Manifest = { dependencies: { zod: "latest" } };
const floatingIssues = verifyLockfile(floating, good);
console.log("latest 범위:", floatingIssues);
assert.equal(floatingIssues.some((issue) => issue.includes("설치 시점마다 결과가 달라질 수 있습니다")), true);

// 같은 lockfile 에서는 항상 같은 설치 계획이 나와야 합니다.
function installPlan(lockfile: Lockfile): string[] {
  return Object.entries(lockfile.packages)
    .map(([path, entry]) => `${path}@${entry.version}#${entry.integrity}`)
    .sort();
}

const planA = installPlan(good);
const planB = installPlan(JSON.parse(JSON.stringify(good)) as Lockfile);
assert.deepEqual(planA, planB, "lockfile 이 같으면 설치 계획도 같아야 합니다");
console.log("설치 계획:", planA);

console.log("✅ 모든 테스트 통과!");
