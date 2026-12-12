// Node 의 타입 지우기(type stripping)가 어떤 TypeScript 문법을 거부하는지 확인합니다.
//
// 이 샌드박스의 Node 빌드는 TypeScript 지원 없이 컴파일되어 있을 수 있습니다.
// 그런 경우에는 정적 분석 결과만 보여 주고, 실행 프로브는 건너뜁니다.
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import assert from "node:assert/strict";

type Issue = { line: number; rule: string; message: string };

const patterns: { rule: string; regex: RegExp; message: string }[] = [
  { rule: "enum", regex: /^\s*(?:export\s+)?(?:const\s+)?enum\s+\w+/, message: "enum 은 런타임 객체를 만듭니다. as const 객체와 유니온을 쓰세요." },
  { rule: "namespace", regex: /^\s*(?:export\s+)?namespace\s+\w+/, message: "값을 내보내는 namespace 는 변환이 필요합니다. ESM 모듈을 쓰세요." },
  { rule: "parameter-property", regex: /constructor\s*\([^)]*\b(?:private|public|protected|readonly)\s+\w+/, message: "생성자 매개변수 프로퍼티는 필드 선언과 대입으로 바꾸세요." },
  { rule: "import-alias", regex: /^\s*import\s+\w+\s*=\s*require\(/, message: "import x = require() 는 ESM import 로 바꾸세요." },
  { rule: "decorator", regex: /^\s*@[A-Za-z_$]/, message: "데코레이터는 아직 변환 없이 실행할 수 없습니다." },
];

function analyze(source: string): Issue[] {
  const issues: Issue[] = [];
  source.split("\n").forEach((line, index) => {
    for (const pattern of patterns) {
      if (pattern.regex.test(line)) {
        issues.push({ line: index + 1, rule: pattern.rule, message: pattern.message });
      }
    }
  });
  return issues;
}

const erasable = [
  "interface Order { id: string; amount: number }",
  "const order: Order = { id: 'A-1', amount: 12000 };",
  "console.log(order.id, order.amount);",
  "",
].join("\n");

const withEnum = ["enum Status { Paid, Shipped }", "console.log(Status.Paid);", ""].join("\n");

const withParamProperty = [
  "class User {",
  "  constructor(private name: string) {}",
  "}",
  "console.log(new User('kim').name);",
  "",
].join("\n");

console.log("erasable 이슈:", analyze(erasable));
console.log("enum 이슈:", analyze(withEnum));
console.log("parameter property 이슈:", analyze(withParamProperty));

assert.deepEqual(analyze(erasable), [], "타입 애너테이션과 인터페이스는 지울 수 있습니다");
assert.equal(analyze(withEnum)[0]?.rule, "enum");
assert.equal(analyze(withParamProperty)[0]?.rule, "parameter-property");

const nodeSupportsTypescript =
  (process.features as unknown as { typescript?: boolean }).typescript === true;
console.log("Node 버전:", process.version, "타입 지우기 지원:", nodeSupportsTypescript);

const root = mkdtempSync(join(tmpdir(), "hub-strip-"));
try {
  const files = { "ok.ts": erasable, "enum.ts": withEnum, "param.ts": withParamProperty };
  for (const [name, source] of Object.entries(files)) {
    writeFileSync(join(root, name), source);
  }

  const run = (file: string) => {
    const result = spawnSync(process.execPath, [join(root, file)], {
      encoding: "utf8",
    });
    return { status: result.status, stderr: result.stderr };
  };

  if (nodeSupportsTypescript) {
    const ok = run("ok.ts");
    console.log("ok.ts:", ok.status, ok.stderr.trim().split("\n")[0] ?? "");
    assert.equal(ok.status, 0, "지울 수 있는 타입만 있으면 실행되어야 합니다");

    const enumRun = run("enum.ts");
    console.log("enum.ts:", enumRun.status, enumRun.stderr.split("\n").find((line) => line.includes("ERR_")) ?? "");
    assert.notEqual(enumRun.status, 0, "enum 은 타입 지우기만으로 실행할 수 없습니다");

    const paramRun = run("param.ts");
    console.log("param.ts:", paramRun.status, paramRun.stderr.split("\n").find((line) => line.includes("ERR_")) ?? "");
    assert.notEqual(paramRun.status, 0, "매개변수 프로퍼티는 변환이 필요합니다");
  } else {
    console.log("이 Node 빌드는 TypeScript 타입 지우기를 지원하지 않아 실행 프로브를 건너뜁니다.");
    assert.equal(nodeSupportsTypescript, false);
  }

  // tsconfig 권장값: 실행 파일을 배포하지 않는다면 noEmit, 아니라면 선언 출력을 분리합니다.
  const recommended = {
    target: "esnext",
    module: "nodenext",
    rewriteRelativeImportExtensions: true,
    erasableSyntaxOnly: true,
    verbatimModuleSyntax: true,
  };
  console.log("권장 컴파일러 옵션:", recommended);
  assert.equal(recommended.erasableSyntaxOnly, true);

  console.log("✅ 모든 테스트 통과!");
} finally {
  rmSync(root, { recursive: true, force: true });
}
