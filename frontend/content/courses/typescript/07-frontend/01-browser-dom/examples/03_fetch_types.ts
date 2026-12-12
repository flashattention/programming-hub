// fetch 와 웹 표준 API 타입
import { z } from "zod";

const OrderSchema = z.object({
  id: z.string().startsWith("A-"),
  amount: z.number().nonnegative(),
  status: z.enum(["paid", "shipped", "cancelled"]),
});
type Order = z.infer<typeof OrderSchema>;

// 1. 네트워크 오류와 HTTP 오류를 구분하는 에러 타입
class HttpError extends Error {
  constructor(readonly status: number) {
    super(`HTTP ${status}`);
    this.name = "HttpError";
  }
}

// 2. fetch 를 주입하면 테스트에서 실제 네트워크 없이 검증할 수 있습니다.
async function fetchOrders(
  fetcher: typeof fetch,
  options: { status?: string; signal?: AbortSignal } = {},
): Promise<Order[]> {
  const params = new URLSearchParams();
  if (options.status) params.set("status", options.status);
  const url = `https://api.example.com/orders?${params.toString()}`;

  const response = await fetcher(url, {
    headers: { accept: "application/json" },
    signal: options.signal,
  });

  if (!response.ok) throw new HttpError(response.status);
  const payload: unknown = await response.json();
  return z.array(OrderSchema).parse(payload);   // 경계에서 검증
}

// 3. 가짜 fetch: Response 객체를 직접 만들어 반환합니다.
const fakeFetch: typeof fetch = async () =>
  new Response(
    JSON.stringify([
      { id: "A-1001", amount: 36000, status: "paid" },
      { id: "A-1002", amount: 12500, status: "shipped" },
    ]),
    { status: 200, headers: { "content-type": "application/json" } },
  );

const orders = await fetchOrders(fakeFetch, { status: "paid" });
console.log("주문 수:", orders.length, "| 첫 주문:", orders[0]?.id);

// 4. HTTP 오류는 상태 코드를 보존합니다.
const notFoundFetch: typeof fetch = async () => new Response("{}", { status: 404 });
try {
  await fetchOrders(notFoundFetch);
} catch (error) {
  if (error instanceof HttpError) console.log("HTTP 오류:", error.status);
}

// 5. 응답이 스키마와 다르면 ZodError 가 납니다. 타입 단언(as)과의 차이입니다.
const wrongFetch: typeof fetch = async () => new Response(JSON.stringify([{ id: "B-1", amount: -1 }]));
try {
  await fetchOrders(wrongFetch);
} catch (error) {
  console.log("스키마 오류:", error instanceof z.ZodError ? error.issues.length : error);
}

// 6. AbortController 로 요청을 취소합니다. 취소는 예외로 전파됩니다.
const controller = new AbortController();
const slowFetch: typeof fetch = (_input, init) =>
  new Promise((_resolve, reject) => {
    init?.signal?.addEventListener("abort", () => {
      reject(new DOMException("The operation was aborted.", "AbortError"));
    });
  });

const pending = fetchOrders(slowFetch, { signal: controller.signal });
controller.abort();
try {
  await pending;
} catch (error) {
  console.log("취소:", error instanceof DOMException ? error.name : error);
}

// 7. URL·Headers 도 표준 API 입니다. 문자열 조합보다 안전합니다.
const url = new URL("https://api.example.com/orders");
url.searchParams.set("page", "2");
url.searchParams.set("limit", "20");
const headers = new Headers({ accept: "application/json" });
headers.set("x-request-id", crypto.randomUUID());
console.log("요청 URL:", url.pathname + url.search);
console.log("헤더:", headers.get("accept"), headers.has("x-request-id"));
