// TypeScript 7 로 올리기 전에 tsconfig 를 감사하고 자동 마이그레이션합니다.
//
// TypeScript 7.0(2026-07-08)은 6.0의 기본값을 이어받고,
// es5 target, node10/classic 해석, baseUrl, amd/umd module 등을 하드 오류로 만듭니다.
// 이 예제는 공식 발표의 마이그레이션 항목을 축소해 점검합니다.
import assert from "node:assert/strict";

type CompilerOptions = {
  target?: string;
  module?: string;
  moduleResolution?: string;
  baseUrl?: string;
  downlevelIteration?: boolean;
  esModuleInterop?: boolean;
  allowSyntheticDefaultImports?: boolean;
  alwaysStrict?: boolean;
  strict?: boolean;
  noUncheckedSideEffectImports?: boolean;
  types?: string[];
  rootDir?: string;
};

type TsConfigLike = { compilerOptions?: CompilerOptions; include?: string[] };

type Finding = {
  severity: "error" | "warning" | "info";
  option: string;
  message: string;
};

function audit(config: TsConfigLike): Finding[] {
  const options = config.compilerOptions ?? {};
  const findings: Finding[] = [];
  const error = (option: string, message: string) => findings.push({ severity: "error", option, message });
  const warning = (option: string, message: string) => findings.push({ severity: "warning", option, message });
  const info = (option: string, message: string) => findings.push({ severity: "info", option, message });

  if (options.target === "es5") error("target", "es5 는 TypeScript 7 에서 지원되지 않습니다. es2022 이상으로 올리세요.");
  if (options.downlevelIteration === true) error("downlevelIteration", "TypeScript 7 에서 지원되지 않습니다.");
  if (["node", "node10", "classic"].includes(options.moduleResolution ?? "")) {
    error("moduleResolution", "node/node10/classic 은 지원되지 않습니다. bundler 또는 nodenext 를 쓰세요.");
  }
  if (["amd", "umd", "systemjs", "none"].includes(options.module ?? "")) {
    error("module", "amd/umd/systemjs/none 은 지원되지 않습니다. esnext 또는 preserve 를 쓰세요.");
  }
  if (options.baseUrl !== undefined) {
    error("baseUrl", "baseUrl 이 제거되었습니다. paths 를 프로젝트 루트 기준으로 바꾸세요.");
  }
  if (options.esModuleInterop === false) error("esModuleInterop", "false 로 둘 수 없습니다.");
  if (options.allowSyntheticDefaultImports === false) {
    error("allowSyntheticDefaultImports", "false 로 둘 수 없습니다.");
  }
  if (options.alwaysStrict === false) error("alwaysStrict", "TypeScript 7 은 항상 strict 모드 코드를 생성합니다.");

  if (options.types === undefined) {
    warning("types", "TypeScript 7 의 types 기본값은 [] 입니다. 전역 타입이 필요하면 명시하세요.");
  }
  if (options.rootDir === undefined && (config.include ?? []).some((path) => path.startsWith("src"))) {
    warning("rootDir", "rootDir 기본값이 ./ 로 바뀌었습니다. src 구조를 유지하려면 rootDir: \"./src\" 를 쓰세요.");
  }
  if (options.strict === undefined) info("strict", "TypeScript 7 의 strict 기본값은 true 입니다.");
  if (options.noUncheckedSideEffectImports === undefined) {
    info("noUncheckedSideEffectImports", "TypeScript 7 의 기본값은 true 입니다.");
  }
  return findings;
}

function migrate(config: TsConfigLike): TsConfigLike {
  const next: TsConfigLike = JSON.parse(JSON.stringify(config)) as TsConfigLike;
  const options = next.compilerOptions ?? {};
  delete options.baseUrl;
  delete options.downlevelIteration;
  options.target = "es2022";
  options.module = "esnext";
  options.moduleResolution = "bundler";
  options.esModuleInterop = true;
  options.allowSyntheticDefaultImports = true;
  options.alwaysStrict = true;
  options.types = options.types ?? ["node"];
  options.rootDir = options.rootDir ?? "./src";
  next.compilerOptions = options;
  return next;
}

const legacy: TsConfigLike = {
  compilerOptions: {
    target: "es5",
    module: "umd",
    moduleResolution: "node",
    baseUrl: "./src",
    downlevelIteration: true,
    esModuleInterop: false,
    alwaysStrict: false,
    strict: true,
  },
  include: ["src"],
};

const legacyFindings = audit(legacy);
console.log("레거시 설정 감사:");
for (const finding of legacyFindings) console.log(`  [${finding.severity}] ${finding.option}: ${finding.message}`);

assert.equal(legacyFindings.filter((finding) => finding.severity === "error").length, 7, "하드 오류 7건이어야 합니다");
assert.equal(legacyFindings.some((finding) => finding.option === "types"), true);
assert.equal(legacyFindings.some((finding) => finding.option === "rootDir"), true);

const fixed = migrate(legacy);
console.log("마이그레이션 결과:", JSON.stringify(fixed.compilerOptions));
const fixedFindings = audit(fixed);
console.log("마이그레이션 후 오류:", fixedFindings.filter((finding) => finding.severity === "error"));
assert.equal(fixedFindings.filter((finding) => finding.severity === "error").length, 0, "마이그레이션 후 오류가 없어야 합니다");
assert.equal(fixed.compilerOptions?.baseUrl, undefined, "baseUrl 은 제거되어야 합니다");
assert.equal(fixed.compilerOptions?.target, "es2022");
assert.equal(fixed.compilerOptions?.moduleResolution, "bundler");

const modern: TsConfigLike = {
  compilerOptions: {
    target: "es2022",
    module: "esnext",
    moduleResolution: "bundler",
    strict: true,
    types: ["node"],
    rootDir: "./src",
  },
  include: ["src"],
};
assert.equal(audit(modern).filter((finding) => finding.severity !== "info").length, 0, "현대 설정은 경고도 없어야 합니다");

console.log("✅ 모든 테스트 통과!");
