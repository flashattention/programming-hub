// 실습: TypeScript 7 tsconfig 감사와 마이그레이션
//
// `audit(config)` 와 `migrate(config)` 를 완성하세요.
//
// audit 규칙
// - error: target === "es5"
// - error: moduleResolution 이 "node" | "node10" | "classic"
// - error: module 이 "amd" | "umd" | "systemjs" | "none"
// - error: baseUrl 이 존재함
// - error: alwaysStrict === false
// - warning: types === undefined (TS7 기본값 [])
// - warning: rootDir === undefined 이고 include 에 "src" 로 시작하는 경로가 있음
//
// migrate 규칙
// - 원본을 변경하지 않고 새 객체를 반환
// - baseUrl, downlevelIteration 제거
// - target "es2022", module "esnext", moduleResolution "bundler"
// - types 가 없으면 ["node"], rootDir 이 없으면 "./src"
//
// Finding 형태: { severity: "error" | "warning" | "info"; option: string; message: string }

import assert from "node:assert/strict";

type CompilerOptions = {
  target?: string;
  module?: string;
  moduleResolution?: string;
  baseUrl?: string;
  downlevelIteration?: boolean;
  alwaysStrict?: boolean;
  types?: string[];
  rootDir?: string;
};

type TsConfigLike = { compilerOptions?: CompilerOptions; include?: string[] };
type Finding = { severity: "error" | "warning" | "info"; option: string; message: string };

export function audit(config: TsConfigLike): Finding[] {
  // TODO: 규칙을 구현하세요.
  return [];
}

export function migrate(config: TsConfigLike): TsConfigLike {
  // TODO: 원본을 바꾸지 말고 새 설정을 반환하세요.
  return config;
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const legacy: TsConfigLike = {
  compilerOptions: {
    target: "es5",
    module: "umd",
    moduleResolution: "node",
    baseUrl: "./src",
    downlevelIteration: true,
    alwaysStrict: false,
  },
  include: ["src"],
};

const findings = audit(legacy);
const errors = findings.filter((finding) => finding.severity === "error").map((finding) => finding.option).sort();
assert.deepEqual(errors, ["alwaysStrict", "baseUrl", "module", "moduleResolution", "target"], "하드 오류 5건을 찾아야 합니다");
assert.equal(findings.some((finding) => finding.severity === "warning" && finding.option === "types"), true);
assert.equal(findings.some((finding) => finding.severity === "warning" && finding.option === "rootDir"), true);

const fixed = migrate(legacy);
assert.equal(fixed.compilerOptions?.target, "es2022");
assert.equal(fixed.compilerOptions?.module, "esnext");
assert.equal(fixed.compilerOptions?.moduleResolution, "bundler");
assert.equal(fixed.compilerOptions?.baseUrl, undefined);
assert.equal(fixed.compilerOptions?.downlevelIteration, undefined);
assert.deepEqual(fixed.compilerOptions?.types, ["node"]);
assert.equal(fixed.compilerOptions?.rootDir, "./src");
assert.equal(legacy.compilerOptions?.target, "es5", "migrate 는 원본을 바꾸지 않아야 합니다");
assert.equal(legacy.compilerOptions?.baseUrl, "./src", "원본의 baseUrl 이 유지되어야 합니다");

const modern: TsConfigLike = {
  compilerOptions: {
    target: "es2022",
    module: "esnext",
    moduleResolution: "bundler",
    alwaysStrict: true,
    types: ["node"],
    rootDir: "./src",
  },
  include: ["src"],
};
assert.equal(audit(modern).filter((finding) => finding.severity !== "info").length, 0, "현대 설정은 오류·경고가 없어야 합니다");

console.log("✅ 모든 테스트 통과!");
