// 실습: 이벤트 위임과 타입 있는 fetch 래퍼
//
// 1. closestDataAction(target)
//    - target 에서 부모로 올라가며 attrs["data-action"] 이 있는 첫 노드를 찾습니다.
//    - 자신도 포함합니다. 없으면 undefined.
//    - 반환: { node, action }
//
// 2. fetchJson(fetcher, url, schema, signal?)
//    - fetcher 는 fetch 또는 테스트용 가짜 함수입니다.
//    - 성공: { ok: true, data: T }
//    - HTTP 오류: { ok: false, status, message: `HTTP ${status}` }
//    - JSON 파싱 실패·스키마 불일치: status 는 응답 상태, message 는 "응답 형식이 올바르지 않습니다"
//    - 네트워크 예외: status 0, message "네트워크 오류"
//    - 취소(AbortError 이거나 signal.aborted): status 0, message "요청이 취소되었습니다"
//    - schema.safeParse 로 검증하고, 성공한 data 만 타입 T 로 돌려줍니다.

import assert from "node:assert/strict";
import { z } from "zod";

export type DomNode = {
  id: string;
  parent: DomNode | null;
  attrs: Record<string, string>;
};

export function closestDataAction(target: DomNode): { node: DomNode; action: string } | undefined {
  let current: DomNode | null = target;
  while (current) {
    const action = current.attrs["data-action"];
    if (action) return { node: current, action };
    current = current.parent;
  }
  return undefined;
}

export type FetchResult<T> =
  | { ok: true; data: T }
  | { ok: false; status: number; message: string };

export async function fetchJson<T>(
  fetcher: typeof fetch,
  url: string,
  schema: z.ZodType<T>,
  signal?: AbortSignal,
): Promise<FetchResult<T>> {
  try {
    const response = await fetcher(url, { headers: { accept: "application/json" }, signal });

    if (!response.ok) {
      return { ok: false, status: response.status, message: `HTTP ${response.status}` };
    }

    let payload: unknown;
    try {
      payload = await response.json();
    } catch {
      return { ok: false, status: response.status, message: "응답 형식이 올바르지 않습니다" };
    }

    const parsed = schema.safeParse(payload);
    if (!parsed.success) {
      return { ok: false, status: response.status, message: "응답 형식이 올바르지 않습니다" };
    }

    return { ok: true, data: parsed.data };
  } catch (error) {
    if (signal?.aborted || (error instanceof DOMException && error.name === "AbortError")) {
      return { ok: false, status: 0, message: "요청이 취소되었습니다" };
    }
    return { ok: false, status: 0, message: "네트워크 오류" };
  }
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const root: DomNode = { id: "root", parent: null, attrs: {} };
const card: DomNode = { id: "card", parent: root, attrs: { "data-action": "open", "data-id": "A-1" } };
const label: DomNode = { id: "label", parent: card, attrs: {} };

assert.deepEqual(
  closestDataAction(label),
  { node: card, action: "open" },
  "자신이 아닌 조상의 data-action 을 찾아야 합니다",
);
assert.deepEqual(
  closestDataAction(card)?.action,
  "open",
  "자신에게 data-action 이 있으면 자신을 반환해야 합니다",
);
assert.equal(closestDataAction(root), undefined, "일치하는 노드가 없으면 undefined 입니다");

const OrderSchema = z.object({ id: z.string(), amount: z.number() });
type Order = z.infer<typeof OrderSchema>;

const okFetch: typeof fetch = async () =>
  new Response(JSON.stringify({ id: "A-1001", amount: 36000 }), {
    status: 200,
    headers: { "content-type": "application/json" },
  });

const success = await fetchJson(okFetch, "/orders/A-1001", OrderSchema);
assert.equal(success.ok, true, "유효한 응답은 성공해야 합니다");
if (success.ok) {
  assert.equal(success.data.amount, 36000, "검증된 데이터를 돌려줘야 합니다");
}

const errorFetch: typeof fetch = async () => new Response("{}", { status: 500 });
const httpError = await fetchJson(errorFetch, "/orders", OrderSchema);
assert.equal(httpError.ok, false, "HTTP 500 은 실패입니다");
if (!httpError.ok) {
  assert.equal(httpError.status, 500, "상태 코드를 보존해야 합니다");
  assert.match(httpError.message, /HTTP 500/, "HTTP 오류 메시지가 있어야 합니다");
}

const wrongFetch: typeof fetch = async () => new Response(JSON.stringify({ id: 1, amount: "x" }));
const invalid = await fetchJson(wrongFetch, "/orders", OrderSchema);
assert.equal(invalid.ok, false, "스키마와 다른 응답은 실패해야 합니다");
if (!invalid.ok) {
  assert.equal(invalid.message, "응답 형식이 올바르지 않습니다", "형식 오류 메시지가 있어야 합니다");
}

const brokenJsonFetch: typeof fetch = async () => new Response("not json");
const broken = await fetchJson(brokenJsonFetch, "/orders", OrderSchema);
assert.equal(broken.ok, false, "JSON 파싱 실패는 실패여야 합니다");

const networkFetch: typeof fetch = async () => {
  throw new TypeError("fetch failed");
};
const network = await fetchJson(networkFetch, "/orders", OrderSchema);
assert.equal(network.ok, false, "네트워크 예외는 실패여야 합니다");
if (!network.ok) {
  assert.equal(network.status, 0, "네트워크 오류의 상태는 0 입니다");
  assert.equal(network.message, "네트워크 오류", "네트워크 오류 메시지가 있어야 합니다");
}

const abortController = new AbortController();
const abortFetch: typeof fetch = async () => {
  abortController.abort();
  throw new DOMException("aborted", "AbortError");
};
const aborted = await fetchJson(abortFetch, "/orders", OrderSchema, abortController.signal);
assert.equal(aborted.ok, false, "취소는 실패 결과입니다");
if (!aborted.ok) {
  assert.equal(aborted.message, "요청이 취소되었습니다", "취소 메시지가 있어야 합니다");
}

console.log("✅ 모든 테스트 통과!");
