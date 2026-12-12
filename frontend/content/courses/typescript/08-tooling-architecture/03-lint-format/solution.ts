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

type Disable = { rules: string[]; hasReason: boolean; line: number };

const DISABLE = /^\s*\/\/\s*lint-disable-next-line\s+([a-z-]+(?:\s*,\s*[a-z-]+)*)(?:\s+--\s*(.+))?\s*$/;

function parseDisables(lines: string[]): Map<number, Disable[]> {
  const map = new Map<number, Disable[]>();
  lines.forEach((line, index) => {
    const match = DISABLE.exec(line);
    if (!match) return;
    const entry: Disable = {
      rules: match[1].split(",").map((rule) => rule.trim()),
      hasReason: Boolean(match[2]?.trim()),
      line: index + 1,
    };
    const target = index + 2;
    map.set(target, [...(map.get(target) ?? []), entry]);
  });
  return map;
}

export function lint(source: string, rules: RuleConfig): Diagnostic[] {
  const lines = source.split("\n");
  const disables = parseDisables(lines);
  const diagnostics: Diagnostic[] = [];

  const severityOf = (rule: RuleName): Severity | null => {
    const setting = rules[rule];
    if (setting === "off") return null;
    return setting === "error" ? "error" : "warning";
  };

  const push = (rule: RuleName, line: number, column: number, message: string, fix?: Diagnostic["fix"]) => {
    const severity = severityOf(rule);
    if (!severity) return;
    const suppressors = disables.get(line) ?? [];
    if (suppressors.some((entry) => entry.rules.includes(rule) || entry.rules.includes("all"))) return;
    diagnostics.push({ rule, line, column, severity, message, ...(fix ? { fix } : {}) });
  };

  lines.forEach((text, index) => {
    const line = index + 1;
    const code = text.trimStart().startsWith("//") ? "" : text;

    for (const match of code.matchAll(/\bconsole\.(log|warn|error|debug)\s*\(/g)) {
      push("no-console", line, (match.index ?? 0) + 1, "console 호출을 제거하거나 로거를 쓰세요");
    }
    for (const match of code.matchAll(/:\s*any\b/g)) {
      push("no-explicit-any", line, (match.index ?? 0) + 1, "any 대신 unknown 이나 구체 타입을 쓰세요");
    }
    for (const match of code.matchAll(/(?<![=!<>])([=!])=(?!=)/g)) {
      const operator = `${match[1]}=`;
      push("eqeqeq", line, (match.index ?? 0) + 1, `${operator} 대신 ${operator}= 을 쓰세요`, {
        from: operator,
        to: `${operator}=`,
      });
    }
    for (const match of code.matchAll(/\bvar\s+(?=[A-Za-z_$])/g)) {
      push("no-var", line, (match.index ?? 0) + 1, "var 대신 let 또는 const 를 쓰세요", {
        from: "var ",
        to: "let ",
      });
    }
  });

  for (const entries of disables.values()) {
    for (const entry of entries) {
      if (entry.hasReason) continue;
      diagnostics.push({
        rule: "disable-comment-without-reason",
        line: entry.line,
        column: 1,
        severity: "warning",
        message: "억제 주석에는 `-- 이유` 를 붙이세요",
      });
    }
  }

  return diagnostics.sort((a, b) => a.line - b.line || a.column - b.column);
}

export function applyFixes(source: string, diagnostics: Diagnostic[]): string {
  const lines = source.split("\n");
  const byLine = new Map<number, Diagnostic[]>();
  for (const diagnostic of diagnostics) {
    if (!diagnostic.fix) continue;
    byLine.set(diagnostic.line, [...(byLine.get(diagnostic.line) ?? []), diagnostic]);
  }
  for (const [line, fixes] of byLine) {
    let text = lines[line - 1] ?? "";
    for (const diagnostic of [...fixes].sort((a, b) => b.column - a.column)) {
      if (!diagnostic.fix) continue;
      const start = diagnostic.column - 1;
      const { from, to } = diagnostic.fix;
      if (text.slice(start, start + from.length) === from) {
        text = text.slice(0, start) + to + text.slice(start + from.length);
      }
    }
    lines[line - 1] = text;
  }
  return lines.join("\n");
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
