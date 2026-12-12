// 타입 인지(type-aware) 린트가 컴파일러 진단 위에 어떻게 만들어지는지 확인합니다.
//
// 1) 임시 프로젝트에서 tsc 를 실행하고 진단을 파싱합니다.
// 2) tsc 가 기본으로 잡지 않는 "floating promise" 를 async 함수 목록으로 탐지합니다.
// 3) await 를 붙이면 탐지가 사라지는지 확인합니다.
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import assert from "node:assert/strict";

type TsDiagnostic = { file: string; line: number; column: number; code: string; message: string };

function parseDiagnostics(output: string): TsDiagnostic[] {
  const result: TsDiagnostic[] = [];
  for (const line of output.split("\n")) {
    const match = /^(.+?)\((\d+),(\d+)\):\s+error\s+(TS\d+):\s+(.+)$/.exec(line.trim());
    if (!match) continue;
    result.push({
      file: match[1],
      line: Number(match[2]),
      column: Number(match[3]),
      code: match[4],
      message: match[5],
    });
  }
  return result;
}

function asyncFunctionNames(source: string): string[] {
  return [...source.matchAll(/async\s+function\s+([A-Za-z_$][\w$]*)/g)].map((match) => match[1]);
}

function findFloatingPromises(source: string, asyncNames: string[]): { line: number; call: string }[] {
  const result: { line: number; call: string }[] = [];
  source.split("\n").forEach((text, index) => {
    const line = text.trim();
    if (line.startsWith("await ") || line.startsWith("return ") || line.startsWith("void ")) return;
    for (const name of asyncNames) {
      if (!line.startsWith(`${name}(`)) continue;
      if (!line.endsWith(");") && !line.endsWith(")")) continue;
      result.push({ line: index + 1, call: line });
    }
  });
  return result;
}

const root = mkdtempSync(join(tmpdir(), "hub-type-aware-"));
mkdirSync(join(root, "src"), { recursive: true });
writeFileSync(join(root, "package.json"), JSON.stringify({ name: "lint-demo", private: true, type: "module" }));
writeFileSync(
  join(root, "tsconfig.json"),
  JSON.stringify(
    {
      compilerOptions: {
        strict: true,
        noEmit: true,
        target: "ESNext",
        module: "preserve",
        moduleResolution: "bundler",
        skipLibCheck: true,
      },
      include: ["src"],
    },
    null,
    2,
  ),
);

const source = [
  "async function fetchOrders(): Promise<number[]> {",
  "  return [1, 2];",
  "}",
  "async function saveOrder(id: string): Promise<void> {",
  '  if (!id) throw new Error("id 없음");',
  "}",
  "function summarize() {",
  "  const count: string = 1;",
  "  fetchOrders();",
  '  saveOrder("A-1");',
  "  return count;",
  "}",
  "summarize();",
  "",
].join("\n");
writeFileSync(join(root, "src/orders.ts"), source);

try {
  const localTsc = join(process.cwd(), "node_modules", ".bin", "tsc");
  const tsc = existsSync(localTsc) ? localTsc : "tsc";
  const run = spawnSync(tsc, ["--noEmit", "--pretty", "false", "-p", "tsconfig.json"], {
    cwd: root,
    encoding: "utf8",
  });
  const output = `${run.stdout}\n${run.stderr}`;
  console.log("tsc 종료 코드:", run.status);
  console.log(output.trim());

  const diagnostics = parseDiagnostics(output);
  assert.equal(run.status === 0, false, "타입 오류가 있으므로 tsc 는 실패해야 합니다");
  assert.equal(diagnostics.length, 1, "타입 오류 1건을 파싱해야 합니다");
  assert.equal(diagnostics[0]?.code, "TS2322", "number 를 string 에 넣은 오류여야 합니다");
  assert.equal(diagnostics[0]?.line, 8, "오류 위치는 8행이어야 합니다");

  const names = asyncFunctionNames(source);
  console.log("async 함수:", names);
  const floating = findFloatingPromises(source, names);
  console.log("floating promise:", floating);
  assert.deepEqual(floating.map((item) => item.line), [9, 10], "await 없이 호출한 async 함수 2건을 찾아야 합니다");

  // tsc 의 기본 진단에는 floating promise 가 없습니다. 타입 인지 린트가 필요한 이유입니다.
  assert.equal(
    diagnostics.some((diagnostic) => diagnostic.message.includes("Promise")),
    false,
    "tsc 기본 진단만으로는 floating promise 를 잡지 못합니다",
  );

  const fixed = ['async function main() {', '  await fetchOrders();', '  await saveOrder("A-1");', "}"].join("\n");
  const fixedFloating = findFloatingPromises(fixed, names);
  console.log("await 를 붙인 뒤 floating:", fixedFloating);
  assert.equal(fixedFloating.length, 0, "await 를 붙이면 floating promise 가 사라져야 합니다");

  console.log("✅ 모든 테스트 통과!");
} finally {
  rmSync(root, { recursive: true, force: true });
}
