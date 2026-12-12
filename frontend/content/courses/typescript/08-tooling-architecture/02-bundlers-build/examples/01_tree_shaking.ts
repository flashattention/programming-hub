// esbuild 로 트리 셰이킹 전후를 비교합니다.
//
// 세 가지 빌드를 만들어 출력과 metafile 을 비교합니다.
// 1) treeShaking: false          — 사용하지 않는 함수까지 포함
// 2) treeShaking: true           — 사용하지 않는 함수 제거, 부수 효과 모듈은 유지
// 3) sideEffects: false          — 부수 효과 모듈까지 제거되는 위험한 설정
import * as esbuild from "esbuild";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import assert from "node:assert/strict";

const root = mkdtempSync(join(tmpdir(), "hub-bundle-"));
const src = join(root, "src");
mkdirSync(src, { recursive: true });

writeFileSync(
  join(src, "index.ts"),
  [
    'import { formatMoney } from "./money.js";',
    'import "./analytics.js";',
    "console.log(formatMoney(1200));",
    "",
  ].join("\n"),
);
writeFileSync(
  join(src, "money.ts"),
  [
    "export function formatMoney(n: number): string {",
    '  return n.toLocaleString("ko-KR") + "원";',
    "}",
    "export function unusedMoney(n: number): number {",
    "  return n * 2;",
    "}",
    "",
  ].join("\n"),
);
writeFileSync(join(src, "analytics.ts"), 'console.log("analytics: page_view");\n');

type BuildResult = { code: string; bytes: number; modules: string[] };

async function build(options: { treeShaking: boolean; sideEffects: string[] | false }): Promise<BuildResult> {
  writeFileSync(
    join(root, "package.json"),
    JSON.stringify({ name: "bundle-demo", private: true, type: "module", sideEffects: options.sideEffects }),
  );
  const result = await esbuild.build({
    absWorkingDir: root,
    entryPoints: ["src/index.ts"],
    bundle: true,
    write: false,
    metafile: true,
    format: "esm",
    platform: "neutral",
    minify: false,
    treeShaking: options.treeShaking,
    outfile: "dist/index.js",
    logLevel: "silent",
  });
  const code = result.outputFiles[0]?.text ?? "";
  assert.ok(result.metafile, "metafile 이 있어야 입력 크기를 분석할 수 있습니다");
  const output = Object.values(result.metafile.outputs)[0];
  const modules = Object.keys(output?.inputs ?? {});
  return { code, bytes: new TextEncoder().encode(code).length, modules };
}

try {
  const naive = await build({ treeShaking: false, sideEffects: ["./src/analytics.ts"] });
  const shaken = await build({ treeShaking: true, sideEffects: ["./src/analytics.ts"] });
  const overzealous = await build({ treeShaking: true, sideEffects: false });

  console.log("treeShaking=false:", naive.bytes, "bytes", naive.modules);
  console.log("treeShaking=true :", shaken.bytes, "bytes", shaken.modules);
  console.log("sideEffects=false:", overzealous.bytes, "bytes", overzealous.modules);
  console.log("--- treeShaking=true 출력 ---");
  console.log(shaken.code);

  assert.equal(naive.code.includes("unusedMoney"), true, "트리 셰이킹을 끄면 unusedMoney 가 남아야 합니다");
  assert.equal(shaken.code.includes("unusedMoney"), false, "트리 셰이킹은 사용하지 않는 함수를 제거해야 합니다");
  assert.equal(shaken.code.includes("analytics: page_view"), true, "sideEffects 에 지정한 모듈은 부수 효과를 유지해야 합니다");
  assert.ok(shaken.bytes < naive.bytes, "트리 셰이킹 후 번들이 더 작아야 합니다");

  assert.equal(
    overzealous.code.includes("analytics: page_view"),
    false,
    "sideEffects: false 는 부수 효과 모듈까지 제거합니다 — 실제로는 위험한 설정입니다",
  );

  console.log("✅ 모든 테스트 통과!");
} finally {
  rmSync(root, { recursive: true, force: true });
}
