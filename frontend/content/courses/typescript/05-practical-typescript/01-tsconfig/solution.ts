// 실습: 팀 표준 tsconfig 만들기
//
// 아래 세 가지를 완성하세요.
//
// 1. recommendedConfig — 팀 표준 설정.
//    strict: true, noUncheckedIndexedAccess: true, exactOptionalPropertyTypes: true,
//    isolatedModules: true, erasableSyntaxOnly: true, verbatimModuleSyntax: true,
//    moduleResolution: "bundler", target: "ES2022", skipLibCheck: true, noEmit: true.
//
// 2. auditConfig(config) — 위험한 설정을 Issue 배열로 돌려줍니다.
//    - strict 가 false       → "strict"
//    - isolatedModules 가 false → "isolatedModules"
//    - moduleResolution 이 "classic" → "moduleResolution"
//    - noEmit 이 false 이고 moduleResolution 이 "bundler" → "noEmit"
//    - target 이 "ES2020" → "target" (팀 기준은 ES2022)
//    문제가 없으면 빈 배열.
//
// 3. mergeConfig(base, override) — base 위에 override 를 덮어쓴 새 설정.

import assert from "node:assert/strict";

type ModuleResolution = "bundler" | "node16" | "nodenext" | "classic";
type Target = "ES2020" | "ES2022" | "ESNext";
type Issue = "strict" | "isolatedModules" | "moduleResolution" | "noEmit" | "target";

type TsConfig = {
  strict: boolean;
  noUncheckedIndexedAccess: boolean;
  exactOptionalPropertyTypes: boolean;
  isolatedModules: boolean;
  erasableSyntaxOnly: boolean;
  verbatimModuleSyntax: boolean;
  moduleResolution: ModuleResolution;
  target: Target;
  skipLibCheck: boolean;
  noEmit: boolean;
};

const recommendedConfig: TsConfig = {
  strict: true,
  noUncheckedIndexedAccess: true,
  exactOptionalPropertyTypes: true,
  isolatedModules: true,
  erasableSyntaxOnly: true,
  verbatimModuleSyntax: true,
  moduleResolution: "bundler",
  target: "ES2022",
  skipLibCheck: true,
  noEmit: true,
};

function auditConfig(config: TsConfig): Issue[] {
  const issues: Issue[] = [];
  if (!config.strict) issues.push("strict");
  if (!config.isolatedModules) issues.push("isolatedModules");
  if (config.moduleResolution === "classic") issues.push("moduleResolution");
  if (!config.noEmit && config.moduleResolution === "bundler") issues.push("noEmit");
  if (config.target === "ES2020") issues.push("target");
  return issues;
}

function mergeConfig(base: TsConfig, override: Partial<TsConfig>): TsConfig {
  return { ...base, ...override };
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
assert.equal(recommendedConfig.strict, true, "strict 는 반드시 true 여야 합니다");
assert.equal(recommendedConfig.noUncheckedIndexedAccess, true, "noUncheckedIndexedAccess 를 켜세요");
assert.equal(recommendedConfig.exactOptionalPropertyTypes, true, "exactOptionalPropertyTypes 를 켜세요");
assert.equal(recommendedConfig.isolatedModules, true, "isolatedModules 를 켜세요");
assert.equal(recommendedConfig.erasableSyntaxOnly, true, "erasableSyntaxOnly 를 켜세요");
assert.equal(recommendedConfig.verbatimModuleSyntax, true, "verbatimModuleSyntax 를 켜세요");
assert.equal(recommendedConfig.moduleResolution, "bundler", "moduleResolution 은 bundler 입니다");
assert.equal(recommendedConfig.target, "ES2022", "target 은 ES2022 입니다");
assert.equal(recommendedConfig.skipLibCheck, true, "skipLibCheck 를 켜세요");
assert.equal(recommendedConfig.noEmit, true, "noEmit 을 켜세요");

assert.deepEqual(auditConfig(recommendedConfig), [], "권장 설정에는 문제가 없어야 합니다");

const legacy: TsConfig = {
  ...recommendedConfig,
  strict: false,
  isolatedModules: false,
  moduleResolution: "classic",
  target: "ES2020",
};
assert.deepEqual(
  [...auditConfig(legacy)].sort(),
  ["isolatedModules", "moduleResolution", "strict", "target"],
  "레거시 설정의 문제를 모두 찾아야 합니다",
);

const bundlerEmit: TsConfig = { ...recommendedConfig, moduleResolution: "bundler", noEmit: false };
assert.deepEqual(auditConfig(bundlerEmit), ["noEmit"], "번들러 해석에서 emit 을 켜면 noEmit 문제가 나야 합니다");

const merged = mergeConfig(recommendedConfig, { noUncheckedIndexedAccess: false });
assert.equal(merged.noUncheckedIndexedAccess, false, "override 값이 적용되어야 합니다");
assert.equal(merged.strict, true, "override 하지 않은 값은 유지되어야 합니다");
assert.equal(recommendedConfig.noUncheckedIndexedAccess, true, "mergeConfig 는 원본을 바꾸지 않아야 합니다");

console.log("✅ 모든 테스트 통과!");
