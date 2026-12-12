// 작은 린트 엔진을 직접 만들어 규칙·억제 주석·자동 수정을 이해합니다.
//
// 실제 ESLint 는 AST 를 사용하지만, 여기서는 줄 단위 규칙으로 핵심 개념만 보여 줍니다.
import assert from "node:assert/strict";

type Severity = "error" | "warning";
type Rule =
  | "no-console"
  | "no-explicit-any"
  | "eqeqeq"
  | "no-var"
  | "disable-comment-without-reason";

type Diagnostic = {
  rule: Rule;
  line: number;
  column: number;
  severity: Severity;
  message: string;
  fix?: { from: string; to: string };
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
    const target = index + 2; // 다음 줄
    map.set(target, [...(map.get(target) ?? []), entry]);
  });
  return map;
}

function lint(source: string): Diagnostic[] {
  const lines = source.split("\n");
  const disables = parseDisables(lines);
  const diagnostics: Diagnostic[] = [];

  const push = (rule: Rule, line: number, column: number, severity: Severity, message: string, fix?: Diagnostic["fix"]) => {
    const suppressors = disables.get(line) ?? [];
    if (suppressors.some((entry) => entry.rules.includes(rule) || entry.rules.includes("all"))) return;
    diagnostics.push({ rule, line, column, severity, message, ...(fix ? { fix } : {}) });
  };

  lines.forEach((text, index) => {
    const line = index + 1;
    const code = text.trimStart().startsWith("//") ? "" : text;

    for (const match of code.matchAll(/\bconsole\.(log|warn|error|debug)\s*\(/g)) {
      push("no-console", line, (match.index ?? 0) + 1, "warning", "console 호출은 운영 코드에서 남기지 마세요");
    }
    for (const match of code.matchAll(/:\s*any\b/g)) {
      push("no-explicit-any", line, (match.index ?? 0) + 1, "warning", "any 대신 unknown 이나 구체 타입을 쓰세요");
    }
    for (const match of code.matchAll(/(?<![=!<>])([=!])=(?!=)/g)) {
      const operator = `${match[1]}=`;
      push("eqeqeq", line, (match.index ?? 0) + 1, "error", `${operator} 대신 ${operator}= 을 쓰세요`, {
        from: operator,
        to: `${operator}=`,
      });
    }
    for (const match of code.matchAll(/\bvar\s+(?=[A-Za-z_$])/g)) {
      push("no-var", line, (match.index ?? 0) + 1, "error", "var 대신 let 또는 const 를 쓰세요", {
        from: "var ",
        to: "let ",
      });
    }
  });

  // 억제 주석 자체도 품질 검사 대상입니다. 이유가 없으면 나중에 왜 남겼는지 알 수 없습니다.
  for (const entries of disables.values()) {
    for (const entry of entries) {
      if (!entry.hasReason) {
        diagnostics.push({
          rule: "disable-comment-without-reason",
          line: entry.line,
          column: 1,
          severity: "warning",
          message: "억제 주석에는 `-- 이유` 를 붙이세요",
        });
      }
    }
  }

  return diagnostics.sort((a, b) => a.line - b.line || a.column - b.column);
}

function applyFixes(source: string, diagnostics: Diagnostic[]): string {
  const lines = source.split("\n");
  const byLine = new Map<number, Diagnostic[]>();
  for (const diagnostic of diagnostics) {
    if (!diagnostic.fix) continue;
    byLine.set(diagnostic.line, [...(byLine.get(diagnostic.line) ?? []), diagnostic]);
  }
  for (const [line, fixes] of byLine) {
    let text = lines[line - 1] ?? "";
    for (const fix of [...fixes].sort((a, b) => b.column - a.column)) {
      if (!fix.fix) continue;
      const start = fix.column - 1;
      if (text.slice(start, start + fix.fix.from.length) === fix.fix.from) {
        text = text.slice(0, start) + fix.fix.to + text.slice(start + fix.fix.from.length);
      }
    }
    lines[line - 1] = text;
  }
  return lines.join("\n");
}

function report(diagnostics: Diagnostic[]): string {
  return diagnostics
    .map((item) => `${String(item.line).padStart(3)}:${item.column} ${item.severity.padEnd(7)} ${item.rule} — ${item.message}`)
    .join("\n");
}

const source = [
  "const debug = true;",
  "var total = 0;",
  "if (total == 0) {",
  '  console.log("empty");',
  "}",
  "const payload: any = { id: 1 };",
  "// lint-disable-next-line no-console -- 운영 장애 조사용",
  'console.log("suppressed");',
  "// lint-disable-next-line no-explicit-any",
  "const hidden: any = 1;",
  "if (total != 1) { total = 1; }",
  "",
].join("\n");

const diagnostics = lint(source);
console.log(report(diagnostics));

const count = (rule: Rule, severity?: Severity) =>
  diagnostics.filter((item) => item.rule === rule && (!severity || item.severity === severity)).length;

assert.equal(count("no-console"), 1, "억제된 console 은 보고하지 않아야 합니다");
assert.equal(count("no-explicit-any"), 1, "억제된 any 는 보고하지 않아야 합니다");
assert.equal(count("eqeqeq"), 2, "== 와 != 를 각각 찾아야 합니다");
assert.equal(count("no-var"), 1, "var 선언을 찾아야 합니다");
assert.equal(count("disable-comment-without-reason"), 1, "이유 없는 억제 주석을 찾아야 합니다");
assert.equal(diagnostics.filter((item) => item.severity === "error").length, 3, "오류 3건이어야 합니다");

const fixed = applyFixes(source, diagnostics);
console.log("--- 자동 수정 후 ---");
console.log(fixed);
assert.equal(fixed.includes("var total"), false, "var 가 let 으로 바뀌어야 합니다");
assert.equal(fixed.includes("total == 0"), false, "== 가 === 로 바뀌어야 합니다");
assert.equal(fixed.includes("total != 1"), false, "!= 가 !== 로 바뀌어야 합니다");
assert.deepEqual(
  lint(fixed).filter((item) => item.severity === "error").map((item) => item.rule),
  [],
  "안전한 수정 후에는 오류가 남지 않아야 합니다",
);

console.log("✅ 모든 테스트 통과!");
