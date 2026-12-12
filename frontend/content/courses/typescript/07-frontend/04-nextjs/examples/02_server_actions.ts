// 서버 액션 시뮬레이션: 검증·권한·태그 무효화
import { z } from "zod";

// 1. 서버 액션은 누구나 POST 로 호출할 수 있는 공개 엔드포인트입니다.
//    UI 에서 폼을 숨겼더라도 서버에서 인증·권한·검증을 다시 해야 합니다.
type Session = { userId: string; role: "customer" | "admin" } | null;

type TagCache = {
  entries: Map<string, { value: unknown; tags: string[] }>;
  get(key: string): unknown;
  set(key: string, value: unknown, tags: string[]): void;
  revalidateTag(tag: string): number;
};

function createTagCache(): TagCache {
  return {
    entries: new Map(),
    get(key) {
      return this.entries.get(key)?.value;
    },
    set(key, value, tags) {
      this.entries.set(key, { value, tags });
    },
    revalidateTag(tag) {
      let removed = 0;
      for (const [key, entry] of this.entries) {
        if (entry.tags.includes(tag)) {
          this.entries.delete(key);
          removed += 1;
        }
      }
      return removed;
    },
  };
}

const CreateOrderSchema = z.object({
  customerId: z.string().min(1),
  amount: z.coerce.number().int().positive(),
});

type ActionResult =
  | { ok: true; orderId: string }
  | { ok: false; code: "UNAUTHORIZED" | "FORBIDDEN" | "VALIDATION_ERROR"; issues?: string[] };

const cache = createTagCache();
let sequence = 0;

function createOrderAction(session: Session, form: Record<string, string>): ActionResult {
  // 2. 인증: 세션이 없으면 거부합니다.
  if (!session) return { ok: false, code: "UNAUTHORIZED" };

  // 3. 권한: 고객은 자신의 주문만 만들 수 있습니다.
  if (session.role === "customer" && form["customerId"] !== session.userId) {
    return { ok: false, code: "FORBIDDEN" };
  }

  // 4. 검증: FormData 값은 모두 문자열입니다.
  const parsed = CreateOrderSchema.safeParse(form);
  if (!parsed.success) {
    return {
      ok: false,
      code: "VALIDATION_ERROR",
      issues: parsed.error.issues.map((issue) => `${issue.path.join(".")}: ${issue.message}`),
    };
  }

  const orderId = `A-${1000 + (sequence += 1)}`;
  cache.set(`order:${orderId}`, { id: orderId, ...parsed.data }, ["orders", `order:${orderId}`]);

  // 5. 변경 후 태그를 무효화합니다. Next.js 에서는 updateTag(즉시) 또는
  //    revalidateTag(stale-while-revalidate)를 사용합니다.
  cache.revalidateTag("orders");

  return { ok: true, orderId };
}

const customer: Session = { userId: "C-01", role: "customer" };
console.log("세션 없음:", createOrderAction(null, { customerId: "C-01", amount: "36000" }));
console.log("권한 없음:", createOrderAction(customer, { customerId: "C-02", amount: "36000" }));
console.log("검증 실패:", createOrderAction(customer, { customerId: "C-01", amount: "-1" }));
console.log("성공:", createOrderAction(customer, { customerId: "C-01", amount: "36000" }));

console.log("캐시 남은 항목:", cache.entries.size);

// 6. 태그 단위 무효화는 관련 목록·상세 캐시를 한 번에 정리합니다.
cache.set("orders:list", [{ id: "A-1001" }], ["orders"]);
cache.set("orders:summary", { total: 36000 }, ["orders"]);
cache.set("customers:C-01", { name: "김민수" }, ["customers"]);
console.log("주문 태그 무효화:", cache.revalidateTag("orders"), "| 남은 캐시:", cache.entries.size);

// 7. 반환값은 UI 에 필요한 최소 정보만. DB 행 전체를 직렬화해 보내지 않습니다.
