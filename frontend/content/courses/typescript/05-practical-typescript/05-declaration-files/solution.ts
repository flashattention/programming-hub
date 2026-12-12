/// <reference path="./legacy-analytics.d.ts" />
// 실습: 선언 파일로 타입 없는 SDK 감싸기
//
// legacy-analytics.d.ts 에 다음 선언이 있습니다.
//   type AnalyticsValue = string | number | boolean
//   type AnalyticsEvent = { name: string; props: Record<string, AnalyticsValue>; timestamp?: number }
//   declare var __BUILD_ID__: string
//
// 아래 네 가지를 완성하세요.
//
// 1. toEvent(name, props)
//    name 이 "app." 으로 시작하지 않으면 Error 를 던집니다.
//    통과하면 { name, props } 를 AnalyticsEvent 로 돌려줍니다.
//
// 2. isAnalyticsEvent(value)
//    value 가 AnalyticsEvent 모양인지 런타임에서 검사하는 타입 가드.
//    name:string, props: 객체, props 의 값은 string|number|boolean 이어야 합니다.
//
// 3. batch(events)
//    이벤트 배열을 받아 { count, names } 를 돌려줍니다.
//
// 4. buildId()
//    전역 __BUILD_ID__ 값을 돌려줍니다.

import assert from "node:assert/strict";
import type { AnalyticsEvent, AnalyticsValue } from "legacy-analytics";

function toEvent(name: string, props: Record<string, AnalyticsValue>): AnalyticsEvent {
  if (!name.startsWith("app.")) throw new Error("이벤트 이름은 app. 으로 시작해야 합니다");
  return { name, props };
}

function isAnalyticsEvent(value: unknown): value is AnalyticsEvent {
  if (typeof value !== "object" || value === null) return false;
  const event = value as Record<string, unknown>;
  if (typeof event.name !== "string" || !event.name.startsWith("app.")) return false;
  if (typeof event.props !== "object" || event.props === null || Array.isArray(event.props)) return false;
  return Object.values(event.props).every(
    (prop) => typeof prop === "string" || typeof prop === "number" || typeof prop === "boolean",
  );
}

function batch(events: AnalyticsEvent[]): { count: number; names: string[] } {
  return { count: events.length, names: events.map((event) => event.name) };
}

function buildId(): string {
  return __BUILD_ID__;
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
(globalThis as unknown as { __BUILD_ID__: string }).__BUILD_ID__ = "build-42";
assert.equal(buildId(), "build-42", "buildId 는 전역 __BUILD_ID__ 를 읽어야 합니다");

const event = toEvent("app.checkout", { amount: 36000, gift: true });
assert.equal(event.name, "app.checkout", "이벤트 이름이 보존되어야 합니다");
assert.equal(event.props.amount, 36000, "props 가 보존되어야 합니다");
assert.throws(() => toEvent("checkout", {}), /app\./, "app. 접두사가 없으면 Error 여야 합니다");
assert.throws(() => toEvent("order.checkout", {}), /app\./, "다른 접두사도 거부해야 합니다");

assert.equal(isAnalyticsEvent(event), true, "올바른 이벤트는 true 입니다");
assert.equal(isAnalyticsEvent({ name: "app.x", props: { ok: true } }), true, "불리언 prop 도 허용됩니다");
assert.equal(isAnalyticsEvent(null), false, "null 은 이벤트가 아닙니다");
assert.equal(isAnalyticsEvent("event"), false, "문자열은 이벤트가 아닙니다");
assert.equal(isAnalyticsEvent({ name: "x", props: {} }), false, "app. 접두사가 없으면 이벤트가 아닙니다");
assert.equal(isAnalyticsEvent({ name: "app.x", props: { nested: { a: 1 } } }), false, "중첩 객체 prop 은 거부해야 합니다");
assert.equal(isAnalyticsEvent({ name: "app.x" }), false, "props 가 없으면 이벤트가 아닙니다");

const summary = batch([
  toEvent("app.view", { page: "orders" }),
  toEvent("app.checkout", { amount: 36000 }),
]);
assert.deepEqual(summary, { count: 2, names: ["app.view", "app.checkout"] }, "batch 는 개수와 이름 목록을 돌려줘야 합니다");
assert.deepEqual(batch([]), { count: 0, names: [] }, "빈 배열도 처리해야 합니다");

if (isAnalyticsEvent(event)) {
  const amount = event.props.amount;
  assert.equal(amount, 36000, "타입 가드로 좁히면 props 에 접근할 수 있어야 합니다");
}

const badProps = () => {
  // @ts-expect-error — props 값은 string | number | boolean 만 허용합니다
  toEvent("app.bad", { nested: { a: 1 } });
};
void badProps;

console.log("✅ 모든 테스트 통과!");
