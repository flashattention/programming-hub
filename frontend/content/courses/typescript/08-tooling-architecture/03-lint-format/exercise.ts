// 실습: 설정 가능한 미니 린터 만들기
//
// `lint(source, config)` 와 `applyFixes(source, diagnostics)` 를 완성하세요.
//
// 규칙
// - no-console: `console.log(` 같은 호출 (기본 warn)
// - no-explicit-any: `: any` 타입 표기 (기본 warn)
// - eqeqeq: `==` 또는 `!=` (기본 error)
// - no-var: `var ` 선언 (기본 error)
//
// 설정
// - config 값이 "off" 인 규칙은 보고하지 않습니다.
// - "warn" 은 warning, "error" 는 error 로 보고합니다.
//
// 억제 주석
// - `// lint-disable-next-line 규칙1, 규칙2 -- 이유` 는 다음 줄의 해당 규칙을 숨깁니다.
// - `all` 을 쓰면 다음 줄의 모든 규칙을 숨깁니다.
// - `-- 이유` 가 없으면 `disable-comment-without-reason` warning 을 추가합니다.
//
// 자동 수정
// - eqeqeq 진단에는 fix { from: "==", to: "===" } 또는 { from: "!=", to: "!==" } 를 넣습니다.
// - no-var 진단에는 fix { from: "var ", to: "let " } 를 넣습니다.
// - applyFixes 는 fix 가 있는 진단만, 같은 줄에서는 뒤에서부터 적용합니다.

import assert from "node:assert/strict";

type RuleName = "no-console" | "no-explicit-any" | "eqeqeq" | "no-var";
type DiagnosticRule = RuleName | "disable-comment-without-reason";
type Severity = "error" | "warning";
type RuleConfig = Record<RuleName, "off" | "warn" | "error">;

type Diagnostic = {
  rule: DiagnosticRule;
  line: number;
  column: number;
  severity: Severity;
  message: string;
  fix?: { from: string; to: string };
};

const config: RuleConfig = {
  "no-console": "warn",
  "no-explicit-any": "warn",
  eqeqeq: "error",
  "no-var": "error",
};

export function lint(source: string, rules: RuleConfig): Diagnostic[] {
  // TODO: 규칙·설정·억제 주석을 처리하세요.
  return [];
}

export function applyFixes(source: string, diagnostics: Diagnostic[]): string {
  // TODO: fix 를 뒤에서부터 적용하세요.
  return source;
}

const source = [
  "var total = 0;",
  "if (total == 0) {",
  '  console.log("empty");',
  "}",
  "const payload: any = { id: 1 };",
  "// lint-disable-next-line no-console -- 장애 조사용",
  'console.log("suppressed");',
  "// lint-disable-next-line eqeqeq -- 의도된 비교",
  "if (total != 1) { total = 1; }",
  "// lint-disable-next-line no-explicit-any",
  "const hidden: any = 1;",
  "if (total != 2) { total = 2; }",
  "",
].join("\n");

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const diagnostics = lint(source, config);
const ruleCount = (rule: DiagnosticRule, severity?: Severity) =>
  diagnostics.filter((item) => item.rule === rule && (!severity || item.severity === severity)).length;

assert.equal(ruleCount("no-var"), 1, "var 선언 1건을 찾아야 합니다");
assert.equal(ruleCount("eqeqeq"), 2, "억제되지 않은 == 와 != 각 1건을 찾아야 합니다");
assert.equal(ruleCount("no-console"), 1, "억제된 console 은 제외해야 합니다");
assert.equal(ruleCount("no-explicit-any"), 1, "any 1건을 찾아야 합니다");
assert.equal(ruleCount("disable-comment-without-reason"), 1, "이유 없는 억제 주석 1건을 찾아야 합니다");
assert.equal(ruleCount("eqeqeq", "error"), 2, "eqeqeq 는 error 여야 합니다");
assert.equal(ruleCount("no-console", "warning"), 1, "no-console 은 warning 이어야 합니다");

const relaxed: RuleConfig = { ...config, "no-console": "off", "no-explicit-any": "off" };
const relaxedDiagnostics = lint(source, relaxed);
assert.equal(relaxedDiagnostics.some((item) => item.rule === "no-console"), false, "off 규칙은 보고하지 않습니다");
assert.equal(relaxedDiagnostics.some((item) => item.rule === "no-explicit-any"), false, "off 규칙은 보고하지 않습니다");
assert.equal(relaxedDiagnostics.some((item) => item.rule === "eqeqeq"), true, "켜진 규칙은 그대로 동작합니다");

const asError: RuleConfig = { ...config, "no-console": "error" };
assert.equal(
  lint(source, asError).some((item) => item.rule === "no-console" && item.severity === "error"),
  true,
  "warn 을 error 로 올릴 수 있어야 합니다",
);

const fixed = applyFixes(source, diagnostics);
assert.equal(fixed.includes("var total"), false, "var 가 let 으로 수정되어야 합니다");
assert.equal(fixed.includes("total == 0"), false, "== 가 === 로 수정되어야 합니다");
assert.equal(fixed.includes("total != 2"), false, "억제되지 않은 != 가 !== 로 수정되어야 합니다");
assert.equal(fixed.includes("total != 1"), true, "억제된 줄은 자동 수정 대상이 아닙니다");
assert.equal(fixed.includes("console.log"), true, "자동 수정이 없는 진단은 코드를 바꾸지 않습니다");
assert.equal(
  lint(fixed, config).filter((item) => item.severity === "error").length,
  0,
  "자동 수정 후에는 오류가 남지 않아야 합니다",
);

console.log("✅ 모든 테스트 통과!");
