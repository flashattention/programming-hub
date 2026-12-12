// 모노레포의 의존성 드리프트와 중복 설치를 찾는 감사 스크립트
//
// 실제 저장소를 건드리지 않도록 임시 디렉터리에 작은 워크스페이스를 만든 뒤,
// package.json 과 lockfile 을 읽어 문제를 보고합니다.
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import assert from "node:assert/strict";

type PackageJson = {
  name: string;
  version: string;
  private?: boolean;
  workspaces?: string[];
  dependencies?: Record<string, string>;
};

type Lockfile = {
  lockfileVersion: number;
  packages: Record<string, { version?: string; integrity?: string }>;
};

type Finding =
  | { kind: "drift"; dependency: string; ranges: { pkg: string; range: string }[] }
  | { kind: "workspace-mismatch"; pkg: string; dependency: string; range: string; localVersion: string }
  | { kind: "duplicate"; dependency: string; versions: string[] };

function parseVersion(raw: string): [number, number, number] {
  const match = /^(\d+)\.(\d+)\.(\d+)/.exec(raw);
  if (!match) throw new Error(`버전 형식을 해석할 수 없습니다: ${raw}`);
  return [Number(match[1]), Number(match[2]), Number(match[3])];
}

function compareVersion(a: string, b: string): number {
  const left = parseVersion(a);
  const right = parseVersion(b);
  for (let i = 0; i < 3; i += 1) {
    if (left[i] !== right[i]) return left[i] - right[i];
  }
  return 0;
}

// 교육용 축소 구현입니다. 실제 프로젝트는 semver 패키지를 씁니다.
export function satisfies(range: string, version: string): boolean {
  if (range.startsWith("workspace:")) {
    const inner = range.slice("workspace:".length);
    if (inner === "*" || inner === "^" || inner === "~") return true;
    return satisfies(inner, version);
  }
  if (range === "*" || range === "latest") return true;
  const match = /^([\^~]?)(\d+\.\d+\.\d+)$/.exec(range.trim());
  if (!match) throw new Error(`지원하지 않는 범위입니다: ${range}`);
  const operator = match[1];
  const target = parseVersion(match[2]);
  const current = parseVersion(version);
  const cmp = compareVersion(version, match[2]);
  if (operator === "^") {
    if (target[0] > 0) return current[0] === target[0] && cmp >= 0;
    if (target[1] > 0) return current[0] === 0 && current[1] === target[1] && cmp >= 0;
    return cmp === 0;
  }
  if (operator === "~") {
    return current[0] === target[0] && current[1] === target[1] && cmp >= 0;
  }
  return cmp === 0;
}

function readJson<T>(path: string): T {
  return JSON.parse(readFileSync(path, "utf8")) as T;
}

const root = mkdtempSync(join(tmpdir(), "hub-monorepo-"));
try {
  const files: Record<string, PackageJson> = {
    "packages/core": {
      name: "@shop/core",
      version: "1.2.0",
      dependencies: { zod: "^4.6.0" },
    },
    "packages/ui": {
      name: "@shop/ui",
      version: "0.4.0",
      dependencies: { "@shop/core": "workspace:*", react: "^19.0.0" },
    },
    "apps/web": {
      name: "@shop/web",
      version: "0.1.0",
      private: true,
      dependencies: { "@shop/core": "^1.2.0", "@shop/ui": "workspace:*", react: "^18.3.0" },
    },
    "apps/admin": {
      name: "@shop/admin",
      version: "0.1.0",
      private: true,
      dependencies: { "@shop/core": "^2.0.0" },
    },
  };

  writeFileSync(
    join(root, "package.json"),
    JSON.stringify({ name: "shop", private: true, workspaces: ["apps/*", "packages/*"] }, null, 2),
  );

  const packages = new Map<string, PackageJson>();
  for (const [dir, manifest] of Object.entries(files)) {
    mkdirSync(join(root, dir), { recursive: true });
    writeFileSync(join(root, dir, "package.json"), JSON.stringify(manifest, null, 2));
    packages.set(manifest.name, manifest);
  }

  const lockfile: Lockfile = {
    lockfileVersion: 3,
    packages: {
      "": { version: "0.0.0" },
      "node_modules/zod": { version: "4.6.7", integrity: "sha512-demo-zod" },
      "node_modules/react": { version: "18.3.1", integrity: "sha512-demo-react-18" },
      "node_modules/@shop/ui/node_modules/react": {
        version: "19.2.0",
        integrity: "sha512-demo-react-19",
      },
    },
  };
  writeFileSync(join(root, "package-lock.json"), JSON.stringify(lockfile, null, 2));

  const manifests = [...packages.values()];

  // 1) 같은 외부 패키지에 서로 다른 범위를 선언했는지 확인합니다.
  const ranges = new Map<string, { pkg: string; range: string }[]>();
  for (const manifest of manifests) {
    for (const [dependency, range] of Object.entries(manifest.dependencies ?? {})) {
      if (dependency.startsWith("@shop/")) continue;
      const list = ranges.get(dependency) ?? [];
      list.push({ pkg: manifest.name, range });
      ranges.set(dependency, list);
    }
  }

  const findings: Finding[] = [];
  for (const [dependency, list] of ranges) {
    if (new Set(list.map((item) => item.range)).size > 1) {
      findings.push({ kind: "drift", dependency, ranges: list });
    }
  }

  // 2) workspace: 프로토콜이 로컬 패키지 버전과 맞는지 확인합니다.
  for (const manifest of manifests) {
    for (const [dependency, range] of Object.entries(manifest.dependencies ?? {})) {
      const local = packages.get(dependency);
      if (!local) continue;
      if (!satisfies(range, local.version)) {
        findings.push({
          kind: "workspace-mismatch",
          pkg: manifest.name,
          dependency,
          range,
          localVersion: local.version,
        });
      }
    }
  }

  // 3) lockfile 에 같은 패키지의 여러 버전이 설치됐는지 확인합니다.
  const installed = new Map<string, Set<string>>();
  for (const [path, entry] of Object.entries(lockfile.packages)) {
    if (!path.includes("node_modules/") || !entry.version) continue;
    const name = path.slice(path.lastIndexOf("node_modules/") + "node_modules/".length);
    const versions = installed.get(name) ?? new Set<string>();
    versions.add(entry.version);
    installed.set(name, versions);
  }
  for (const [dependency, versions] of installed) {
    if (versions.size > 1) {
      findings.push({ kind: "duplicate", dependency, versions: [...versions].sort() });
    }
  }

  console.log(`워크스페이스 패키지: ${manifests.length}개`);
  console.log("발견된 문제:");
  for (const finding of findings) {
    if (finding.kind === "drift") {
      const detail = finding.ranges.map((item) => `${item.pkg}=${item.range}`).join(", ");
      console.log(`- 드리프트 ${finding.dependency}: ${detail}`);
    } else if (finding.kind === "workspace-mismatch") {
      console.log(
        `- 버전 불일치 ${finding.pkg} → ${finding.dependency}@${finding.range} (로컬 ${finding.localVersion})`,
      );
    } else {
      console.log(`- 중복 설치 ${finding.dependency}: ${finding.versions.join(", ")}`);
    }
  }

  assert.equal(findings.filter((f) => f.kind === "drift").length, 1, "react 범위 드리프트를 찾아야 합니다");
  assert.equal(
    findings.filter((f) => f.kind === "workspace-mismatch").length,
    1,
    "@shop/core 범위가 로컬 버전과 맞지 않는 패키지를 찾아야 합니다",
  );
  assert.equal(findings.filter((f) => f.kind === "duplicate").length, 1, "react 중복 설치를 찾아야 합니다");
  assert.equal(satisfies("^1.2.0", "1.9.3"), true, "^1.2.0 은 1.x 안에서 1.2.0 이상을 허용합니다");
  assert.equal(satisfies("~1.2.0", "1.3.0"), false, "~1.2.0 은 1.2.x 만 허용합니다");
  assert.equal(satisfies("^0.4.0", "0.5.0"), false, "0.x 에서 ^ 는 마이너를 고정합니다");

  console.log("✅ 모든 테스트 통과!");
} finally {
  rmSync(root, { recursive: true, force: true });
}
