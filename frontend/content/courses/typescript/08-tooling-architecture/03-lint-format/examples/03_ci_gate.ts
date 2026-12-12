// CI 에서 포맷 검사와 린트 경고 예산(baseline)을 함께 집행합니다.
//
// - 포맷 규칙: 탭 금지, 줄 끝 공백 금지, 파일 끝 개행, 최대 100자
// - 린트 경고: 기존 부채는 baseline 으로 허용하되, 늘어나면 실패
// - 오류(error)는 baseline 과 무관하게 실패
import assert from "node:assert/strict";

type FormatIssue = { line: number; rule: string; message: string };
type LintDiagnostic = { rule: string; severity: "error" | "warning" };

function checkFormat(source: string): FormatIssue[] {
  const issues: FormatIssue[] = [];
  const lines = source.split("\n");
  lines.forEach((text, index) => {
    if (text.includes("\t")) {
      issues.push({ line: index + 1, rule: "no-tabs", message: "탭 대신 공백을 쓰세요" });
    }
    if (/[ \t]+$/.test(text)) {
      issues.push({ line: index + 1, rule: "no-trailing-spaces", message: "줄 끝 공백을 제거하세요" });
    }
    if (text.length > 100) {
      issues.push({ line: index + 1, rule: "max-len", message: `줄이 100자를 넘습니다 (${text.length}자)` });
    }
  });
  if (!source.endsWith("\n")) {
    issues.push({ line: lines.length, rule: "final-newline", message: "파일 끝에 개행이 필요합니다" });
  }
  return issues;
}

function formatWhitespace(source: string): string {
  const lines = source.replace(/\r\n/g, "\n").split("\n").map((line) => line.replace(/\t/g, "  ").trimEnd());
  while (lines.length > 1 && lines[lines.length - 1] === "") lines.pop();
  return `${lines.join("\n")}\n`;
}

function countByRule(diagnostics: LintDiagnostic[]): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const diagnostic of diagnostics) {
    if (diagnostic.severity !== "warning") continue;
    counts[diagnostic.rule] = (counts[diagnostic.rule] ?? 0) + 1;
  }
  return counts;
}

function gate(
  diagnostics: LintDiagnostic[],
  baseline: Record<string, number>,
): { exitCode: number; increased: string[]; errors: number } {
  const current = countByRule(diagnostics);
  const increased = Object.keys(current)
    .filter((rule) => (current[rule] ?? 0) > (baseline[rule] ?? 0))
    .sort();
  const errors = diagnostics.filter((item) => item.severity === "error").length;
  return { exitCode: errors > 0 || increased.length > 0 ? 1 : 0, increased, errors };
}

const messy = 'const total = 1;\t\nconsole.log(total);   \nconst payload: any = {};';

const formatIssues = checkFormat(messy);
console.log("포맷 문제:", formatIssues);
assert.deepEqual(
  [...new Set(formatIssues.map((issue) => issue.rule))].sort(),
  ["final-newline", "no-tabs", "no-trailing-spaces"],
  "탭·줄 끝 공백·끝 개행 문제를 모두 찾아야 합니다",
);

const formatted = formatWhitespace(messy);
console.log("포맷 결과:", JSON.stringify(formatted));
assert.deepEqual(checkFormat(formatted), [], "포맷 후에는 문제가 없어야 합니다");

const diagnostics: LintDiagnostic[] = [
  { rule: "no-console", severity: "warning" },
  { rule: "no-explicit-any", severity: "warning" },
];
assert.equal(gate(diagnostics, { "no-console": 2, "no-explicit-any": 1 }).exitCode, 0, "baseline 이내면 통과해야 합니다");

const exceeded = gate(diagnostics, { "no-console": 0, "no-explicit-any": 1 });
console.log("예산 초과:", exceeded);
assert.equal(exceeded.exitCode, 1, "경고가 baseline 을 넘으면 실패해야 합니다");
assert.deepEqual(exceeded.increased, ["no-console"], "초과한 규칙만 보고해야 합니다");

const withError = gate([...diagnostics, { rule: "eqeqeq", severity: "error" }], { "no-console": 5, "no-explicit-any": 5 });
console.log("오류 포함:", withError);
assert.equal(withError.exitCode, 1, "오류는 baseline 과 무관하게 실패해야 합니다");
assert.equal(withError.errors, 1);

console.log("CI 요약: 포맷 3건 수정, 경고 예산 0건 초과, 오류 1건");
console.log("✅ 모든 테스트 통과!");
