// 환경 변수 검증: 애플리케이션 시작 시 한 번
import { z } from "zod";

const EnvSchema = z.object({
  NODE_ENV: z.enum(["development", "test", "production"]).default("development"),
  PORT: z.coerce.number().int().min(1).max(65535).default(3000),
  DATABASE_URL: z.url(),
  COUPONS: z
    .enum(["true", "false"])
    .default("false")
    .transform((value) => value === "true"),
  LOG_LEVEL: z.enum(["debug", "info", "warn", "error"]).default("info"),
});

type Env = z.infer<typeof EnvSchema>;

function loadEnv(source: Record<string, string | undefined>): Env {
  return EnvSchema.parse(source);
}

const env = loadEnv({
  NODE_ENV: "production",
  PORT: "8080",
  DATABASE_URL: "postgres://app:secret@localhost:5432/orders",
  COUPONS: "true",
});

console.log("환경:", env.NODE_ENV, env.PORT, env.COUPONS, env.LOG_LEVEL);

// 기본값은 입력이 없을 때 적용됩니다.
const defaults = loadEnv({
  DATABASE_URL: "postgres://localhost:5432/dev",
});
console.log("기본값:", defaults.NODE_ENV, defaults.PORT, defaults.COUPONS);

// 숫자 문자열은 coerce 로 변환되지만, 숫자가 아니면 실패합니다.
try {
  loadEnv({
    PORT: "팔천",
    DATABASE_URL: "postgres://localhost:5432/dev",
  });
} catch (error) {
  if (error instanceof z.ZodError) {
    console.log("PORT 오류:", error.issues[0]?.message);
  }
}

// URL 형식도 검증합니다.
try {
  loadEnv({ DATABASE_URL: "not-a-url" });
} catch (error) {
  if (error instanceof z.ZodError) {
    console.log("DB URL 오류:", error.issues[0]?.path.join("."), error.issues[0]?.message);
  }
}

// 비밀 값은 로그에 남기지 않습니다. 검증 후 필요한 값만 꺼내 씁니다.
const publicConfig = {
  nodeEnv: env.NODE_ENV,
  port: env.PORT,
  databaseHost: new URL(env.DATABASE_URL).host,
  coupons: env.COUPONS,
};
console.log("공개 설정:", publicConfig);

// transform 으로 파생 값을 만들 수도 있습니다.
const PortSchema = z.coerce.number().int().min(1).max(65535).transform((port) => `http://localhost:${port}`);
const baseUrl = PortSchema.parse("3000");
console.log("base URL:", baseUrl);

// @ts-expect-error — COUPONS 는 boolean 으로 변환된 뒤에는 문자열이 아닙니다
const wrong: boolean = env.COUPONS === "true";
void wrong;
