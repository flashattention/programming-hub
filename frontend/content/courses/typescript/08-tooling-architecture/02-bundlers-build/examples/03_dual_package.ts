// ESM 과 CommonJS 를 동시에 배포할 때 생기는 "이중 패키지 위험"을 재현합니다.
//
// 같은 소스를 두 번들로 만들고 exports 맵으로 연결한 뒤,
// import 와 require 가 서로 다른 모듈 인스턴스를 갖는지 확인합니다.
import * as esbuild from "esbuild";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";

type Lib = {
  increment(): number;
  getCount(): number;
  formatPrice(n: number): string;
};

const root = mkdtempSync(join(tmpdir(), "hub-dual-"));
mkdirSync(join(root, "src"), { recursive: true });
mkdirSync(join(root, "dist"), { recursive: true });

writeFileSync(
  join(root, "src/index.ts"),
  [
    "let count = 0;",
    "export function increment(): number {",
    "  count += 1;",
    "  return count;",
    "}",
    "export function getCount(): number {",
    "  return count;",
    "}",
    "export function formatPrice(n: number): string {",
    '  return n.toLocaleString("ko-KR") + "원";',
    "}",
    "",
  ].join("\n"),
);

try {
  for (const [format, outfile] of [
    ["esm", "dist/index.mjs"],
    ["cjs", "dist/index.cjs"],
  ] as const) {
    await esbuild.build({
      absWorkingDir: root,
      entryPoints: ["src/index.ts"],
      bundle: true,
      format,
      platform: "neutral",
      outfile,
      logLevel: "silent",
    });
  }

  writeFileSync(
    join(root, "dist/index.d.ts"),
    [
      "export declare function increment(): number;",
      "export declare function getCount(): number;",
      "export declare function formatPrice(n: number): string;",
      "",
    ].join("\n"),
  );

  writeFileSync(
    join(root, "package.json"),
    JSON.stringify(
      {
        name: "demo-lib",
        version: "1.0.0",
        type: "module",
        exports: {
          ".": {
            types: "./dist/index.d.ts",
            import: "./dist/index.mjs",
            require: "./dist/index.cjs",
          },
        },
      },
      null,
      2,
    ),
  );

  // 같은 패키지 안에서는 패키지 이름으로 자신을 참조할 수 있습니다(self-reference).
  const requireFromHere = createRequire(join(root, "app.cjs"));
  const cjsPath = requireFromHere.resolve("demo-lib");
  console.log("require 조건 해석:", cjsPath.replace(root, "<tmp>"));
  assert.ok(cjsPath.endsWith("dist/index.cjs"), "require 조건은 CJS 번들을 선택해야 합니다");

  const esmProbe = spawnSync(
    process.execPath,
    ["--input-type=module", "-e", 'console.log(import.meta.resolve("demo-lib"))'],
    { cwd: root, encoding: "utf8" },
  );
  const esmUrl = esmProbe.stdout.trim();
  console.log("import 조건 해석:", esmUrl.replace(root, "<tmp>"));
  assert.equal(esmProbe.status, 0, esmProbe.stderr);
  assert.ok(esmUrl.endsWith("dist/index.mjs"), "import 조건은 ESM 번들을 선택해야 합니다");

  const esm = (await import(pathToFileURL(join(root, "dist/index.mjs")).href)) as Lib;
  const cjs = requireFromHere(join(root, "dist/index.cjs")) as Lib;

  assert.equal(esm.formatPrice(1200), "1,200원");
  assert.equal(cjs.formatPrice(1200), "1,200원");
  console.log("두 형식 모두 formatPrice:", esm.formatPrice(1200), cjs.formatPrice(1200));

  // 여기서 문제가 드러납니다. 같은 패키지인데 상태가 두 벌입니다.
  esm.increment();
  esm.increment();
  cjs.increment();
  console.log("ESM count:", esm.getCount(), "CJS count:", cjs.getCount());
  assert.equal(esm.getCount(), 2, "ESM 인스턴스는 자기 상태를 유지합니다");
  assert.equal(cjs.getCount(), 1, "CJS 인스턴스는 별도 상태를 갖습니다 — 이중 패키지 위험");

  console.log("✅ 모든 테스트 통과!");
} finally {
  rmSync(root, { recursive: true, force: true });
}
