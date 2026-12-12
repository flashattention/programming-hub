// 미들웨어 실행 순서와 오류 경계
import { Hono } from "hono";

type Env = { Variables: { user: string } };
const app = new Hono<Env>();
const trace: string[] = [];

// 1. 가장 바깥 미들웨어: 요청 전후를 모두 감쌉니다.
app.use("*", async (c, next) => {
  trace.push("outer:before");
  await next();
  trace.push(`outer:after(${c.res.status})`);
});

// 2. 공통 응답 헤더. 라우트보다 먼저 등록해야 모든 응답을 감쌉니다.
app.use("*", async (c, next) => {
  c.header("cache-control", "no-store");
  c.header("x-content-type-options", "nosniff");
  await next();
});

// 3. 특정 경로에만 적용되는 인증 미들웨어. next() 를 부르지 않으면 이후 단계는 실행되지 않습니다.
app.use("/orders/*", async (c, next) => {
  trace.push("auth:before");
  const token = c.req.header("authorization");
  if (token !== "Bearer demo-token") {
    trace.push("auth:reject");
    return c.json({ error: { code: "UNAUTHORIZED" } }, 401);
  }
  c.set("user", "u-01");
  await next();
  trace.push("auth:after");
});

app.get("/orders/:id", (c) => {
  trace.push("handler");
  return c.json({ id: c.req.param("id"), user: c.get("user") });
});

app.get("/boom", () => {
  trace.push("handler:throw");
  throw new Error("재고 서비스 응답 없음");
});

// 4. onError 는 라우트·미들웨어에서 던진 예외를 받습니다. 이때도 바깥 미들웨어의 after 는 실행됩니다.
app.onError((error, c) => {
  trace.push(`onError:${error.message}`);
  return c.json({ error: { code: "INTERNAL", message: "잠시 후 다시 시도해 주세요" } }, 500);
});

const unauthorized = await app.request("/orders/A-1001");
console.log("인증 없음:", unauthorized.status, await unauthorized.json());

trace.length = 0;
const ok = await app.request("/orders/A-1001", { headers: { authorization: "Bearer demo-token" } });
console.log("인증 성공:", ok.status, await ok.json());
console.log("실행 순서:", trace.join(" → "));

trace.length = 0;
const failed = await app.request("/boom");
console.log("예외:", failed.status, await failed.json());
console.log("실행 순서:", trace.join(" → "));

// 5. 앞서 등록한 보안 헤더 미들웨어가 실제 응답에 붙었는지 확인합니다.
const secured = await app.request("/orders/A-1001", { headers: { authorization: "Bearer demo-token" } });
console.log("보안 헤더:", secured.headers.get("cache-control"), secured.headers.get("x-content-type-options"));
