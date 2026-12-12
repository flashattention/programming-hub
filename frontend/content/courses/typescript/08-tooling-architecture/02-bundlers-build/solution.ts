// 실습: esbuild 로 트리 셰이킹 설정을 비교하는 함수 만들기
//
// `bundle()` 을 완성하세요.
//
// - root 의 src/index.ts 를 entry 로 번들합니다.
// - format 은 "esm", platform 은 "neutral", minify 는 false, write 는 false, metafile 은 true.
// - package.json 의 sideEffects 에 sideEffects 인자를 그대로 기록합니다.
// - outfile 은 "dist/index.js" 로 지정합니다.
// - 반환값:
//   { code: 번들 코드, bytes: UTF-8 바이트 길이, modules: metafile 에 기록된 입력 모듈 경로 }
//
// 그 아래 시나리오는 직접 수정하지 마세요.

import * as esbuild from "esbuild";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import assert from "node:assert/strict";

type BuildSummary = { code: string; bytes: number; modules: string[] };

const root = mkdtempSync(join(tmpdir(), "hub-exercise-bundle-"));
mkdirSync(join(root, "src"), { recursive: true });
writeFileSync(
  join(root, "src/index.ts"),
  'import { formatMoney } from "./money.js";\nimport "./analytics.js";\nconsole.log(formatMoney(1200));\n',
);
writeFileSync(
  join(root, "src/money.ts"),
  'export function formatMoney(n: number): string { return n.toLocaleString("ko-KR") + "원"; }\nexport function unusedMoney(n: number): number { return n * 2; }\n',
);
writeFileSync(join(root, "src/analytics.ts"), 'console.log("analytics: page_view");\n');

async function bundle(workspace: string, treeShaking: boolean, sideEffects: string[] | false): Promise<BuildSummary> {
  writeFileSync(
    join(workspace, "package.json"),
    JSON.stringify({ name: "exercise-bundle", private: true, type: "module", sideEffects }),
  );
  const result = await esbuild.build({
    absWorkingDir: workspace,
    entryPoints: ["src/index.ts"],
    bundle: true,
    write: false,
    metafile: true,
    format: "esm",
    platform: "neutral",
    minify: false,
    treeShaking,
    outfile: "dist/index.js",
    logLevel: "silent",
  });
  const code = result.outputFiles[0]?.text ?? "";
  const output = Object.values(result.metafile?.outputs ?? {})[0];
  return {
    code,
    bytes: new TextEncoder().encode(code).length,
    modules: Object.keys(output?.inputs ?? {}),
  };
}

try {
  const naive = await bundle(root, false, ["./src/analytics.ts"]);
  const shaken = await bundle(root, true, ["./src/analytics.ts"]);
  const overzealous = await bundle(root, true, false);

  console.log("naive:", naive.bytes, "bytes", naive.modules);
  console.log("shaken:", shaken.bytes, "bytes", shaken.modules);
  console.log("sideEffects=false:", overzealous.bytes, "bytes", overzealous.modules);

  // ---- 자가 채점 (이 아래는 수정하지 마세요)
  assert.ok(naive.bytes > 0, "bundle() 이 번들 코드를 반환해야 합니다");
  assert.equal(naive.code.includes("unusedMoney"), true, "트리 셰이킹을 끄면 unusedMoney 가 남습니다");
  assert.equal(shaken.code.includes("unusedMoney"), false, "트리 셰이킹은 사용하지 않는 함수를 제거합니다");
  assert.equal(shaken.code.includes("analytics: page_view"), true, "sideEffects 에 지정한 모듈은 유지됩니다");
  assert.ok(shaken.bytes < naive.bytes, "트리 셰이킹 후 번들이 더 작아야 합니다");
  assert.equal(
    overzealous.code.includes("analytics: page_view"),
    false,
    "sideEffects: false 는 부수 효과 모듈까지 제거합니다",
  );
  assert.equal(shaken.modules.includes("src/money.ts"), true, "metafile 에 money 모듈이 있어야 합니다");
  assert.equal(shaken.modules.includes("src/analytics.ts"), true, "metafile 에 analytics 모듈이 있어야 합니다");

  console.log("✅ 모든 테스트 통과!");
} finally {
  rmSync(root, { recursive: true, force: true });
}
