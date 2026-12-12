// 팀 tsconfig 감사하기: 위험한 설정을 찾아내는 함수
export {};

type ModuleResolution = "bundler" | "node16" | "nodenext" | "classic";
type Target = "ES2020" | "ES2022" | "ESNext";

type TsConfig = {
  strict: boolean;
  noUncheckedIndexedAccess: boolean;
  exactOptionalPropertyTypes: boolean;
  isolatedModules: boolean;
  erasableSyntaxOnly: boolean;
  verbatimModuleSyntax: boolean;
  moduleResolution: ModuleResolution;
  target: Target;
  skipLibCheck: boolean;
  noEmit: boolean;
};

const recommended: TsConfig = {
  strict: true,
  noUncheckedIndexedAccess: true,
  exactOptionalPropertyTypes: true,
  isolatedModules: true,
  erasableSyntaxOnly: true,
  verbatimModuleSyntax: true,
  moduleResolution: "bundler",
  target: "ES2022",
  skipLibCheck: true,
  noEmit: true,
};

function auditConfig(config: TsConfig): string[] {
  const issues: string[] = [];
  if (!config.strict) issues.push("strict 를 켜세요");
  if (!config.isolatedModules) issues.push("isolatedModules 를 켜세요");
  if (config.moduleResolution === "classic") issues.push("moduleResolution classic 은 사용하지 마세요");
  if (!config.noEmit && config.moduleResolution === "bundler") issues.push("번들러 해석에서는 noEmit 이 안전합니다");
  if (config.target === "ES2020") issues.push("target 은 ES2022 이상을 권장합니다");
  return issues;
}

console.log("권장 설정 감사:", auditConfig(recommended));

const legacy: TsConfig = {
  ...recommended,
  strict: false,
  isolatedModules: false,
  moduleResolution: "classic",
  target: "ES2020",
};
console.log("레거시 설정 문제:", auditConfig(legacy));

// 설정 병합: 기본값 위에 프로젝트별 값을 덮어씁니다.
function mergeConfig(base: TsConfig, override: Partial<TsConfig>): TsConfig {
  return { ...base, ...override };
}

const appConfig = mergeConfig(recommended, { noUncheckedIndexedAccess: false });
console.log("앱 설정:", appConfig.noUncheckedIndexedAccess, appConfig.strict);

// project references 는 앱과 라이브러리를 분리해 증분 빌드합니다.
const references = {
  composite: true,
  declaration: true,
  incremental: true,
} as const;
console.log("프로젝트 레퍼런스:", references);

// @ts-expect-error — target 은 정해진 리터럴만 허용합니다
const badTarget: Target = "ES5";
void badTarget;
