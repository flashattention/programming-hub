// 소스맵이 스택 트레이스를 원본 TypeScript 위치로 되돌리는 과정을 확인합니다.
//
// 1) esbuild 로 TS 를 번들하고 linked 소스맵을 만듭니다.
// 2) map 의 mappings(VLQ)를 직접 해독해 생성 줄 → 원본 줄을 계산합니다.
// 3) node --enable-source-maps 로 실행해 실제 스택 트레이스가 TS 파일을 가리키는지 봅니다.
import * as esbuild from "esbuild";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import assert from "node:assert/strict";

const BASE64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

// Base64 VLQ 한 세그먼트를 숫자 배열로 바꿉니다.
function decodeVlq(segment: string): number[] {
  const values: number[] = [];
  let value = 0;
  let shift = 0;
  for (const char of segment) {
    const digit = BASE64.indexOf(char);
    if (digit < 0) throw new Error(`잘못된 VLQ 문자: ${char}`);
    const continuation = (digit & 32) !== 0;
    value += (digit & 31) << shift;
    if (continuation) {
      shift += 5;
      continue;
    }
    const negative = (value & 1) === 1;
    value >>= 1;
    values.push(negative ? -value : value);
    value = 0;
    shift = 0;
  }
  return values;
}

type Mapping = { generatedLine: number; sourceIndex: number; sourceLine: number };

function decodeMappings(mappings: string): Mapping[] {
  const result: Mapping[] = [];
  let sourceIndex = 0;
  let sourceLine = 0;
  let sourceColumn = 0;
  mappings.split(";").forEach((line, generatedLine) => {
    let generatedColumn = 0;
    for (const segment of line.split(",")) {
      if (!segment) continue;
      const fields = decodeVlq(segment);
      generatedColumn += fields[0] ?? 0;
      if (fields.length >= 4) {
        sourceIndex += fields[1] ?? 0;
        sourceLine += fields[2] ?? 0;
        sourceColumn += fields[3] ?? 0;
        result.push({ generatedLine, sourceIndex, sourceLine });
      }
    }
  });
  return result;
}

const root = mkdtempSync(join(tmpdir(), "hub-sourcemap-"));
const src = join(root, "src");
const dist = join(root, "dist");
mkdirSync(src, { recursive: true });
mkdirSync(dist, { recursive: true });

writeFileSync(join(root, "package.json"), JSON.stringify({ name: "map-demo", private: true, type: "module" }));
writeFileSync(
  join(src, "checkout.ts"),
  [
    "export function checkout(total: number): number {",
    "  if (total <= 0) {",
    '    throw new Error("결제 금액은 0보다 커야 합니다");',
    "  }",
    "  return total;",
    "}",
    "console.log(checkout(0));",
    "",
  ].join("\n"),
);

try {
  await esbuild.build({
    absWorkingDir: root,
    entryPoints: ["src/checkout.ts"],
    bundle: true,
    format: "esm",
    platform: "node",
    outfile: "dist/checkout.js",
    sourcemap: "linked",
    logLevel: "silent",
  });

  const code = readFileSync(join(dist, "checkout.js"), "utf8");
  const map = JSON.parse(readFileSync(join(dist, "checkout.js.map"), "utf8")) as {
    version: number;
    sources: string[];
    sourcesContent: string[];
    mappings: string;
  };

  console.log("생성 코드 일부:", code.split("\n").slice(0, 5).join(" / "));
  console.log("sources:", map.sources);
  assert.equal(map.version, 3, "소스맵 버전은 3이어야 합니다");
  assert.equal(map.sources[0], "../src/checkout.ts", "소스맵은 원본 TS 파일을 가리켜야 합니다");
  assert.ok(map.sourcesContent[0]?.includes("결제 금액"), "sourcesContent 에 원본이 들어 있어야 합니다");

  const mappings = decodeMappings(map.mappings);
  const throwGeneratedLine = code.split("\n").findIndex((line) => line.includes("throw new Error"));
  const throwMapping = mappings.find((item) => item.generatedLine === throwGeneratedLine);
  assert.ok(throwMapping, "throw 줄에 대한 매핑이 있어야 합니다");
  const originalLine = map.sourcesContent[0]?.split("\n")[throwMapping.sourceLine] ?? "";
  console.log(`생성 ${throwGeneratedLine + 1}행 → 원본 ${throwMapping.sourceLine + 1}행: ${originalLine.trim()}`);
  assert.equal(throwMapping.sourceLine + 1, 3, "throw 는 원본 3행이어야 합니다");

  const run = spawnSync(process.execPath, ["--enable-source-maps", join(dist, "checkout.js")], {
    encoding: "utf8",
  });
  console.log("실행 종료 코드:", run.status);
  console.log(run.stderr.split("\n").slice(0, 8).join("\n"));
  assert.equal(run.status, 1, "예제는 일부러 예외를 던집니다");
  assert.ok(
    run.stderr.includes("src/checkout.ts:3"),
    "source map 이 있으면 스택 트레이스가 원본 TS 3행을 가리켜야 합니다",
  );

  console.log("✅ 모든 테스트 통과!");
} finally {
  rmSync(root, { recursive: true, force: true });
}
