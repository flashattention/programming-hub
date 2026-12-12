// zod 로 API 응답 검증하기: 스키마에서 타입 추론
import { z } from "zod";

const OrderItemSchema = z.object({
  sku: z.string().min(1),
  quantity: z.number().int().positive(),
});

const OrderSchema = z.object({
  id: z.string().startsWith("A-"),
  customerId: z.string().min(1),
  amount: z.number().nonnegative(),
  status: z.enum(["paid", "shipped", "cancelled"]),
  items: z.array(OrderItemSchema).min(1),
  note: z.string().optional(),
});

type Order = z.infer<typeof OrderSchema>;
type OrderStatus = Order["status"];

const raw: unknown = {
  id: "A-1001",
  customerId: "C-01",
  amount: 36000,
  status: "paid",
  items: [{ sku: "KB-01", quantity: 2 }],
};

const result = OrderSchema.safeParse(raw);
if (result.success) {
  const order: Order = result.data;
  const status: OrderStatus = order.status;
  console.log("검증 통과:", order.id, status, order.items[0]?.sku);
} else {
  console.log("검증 실패:", result.error.issues.map((issue) => issue.message));
}

// 잘못된 응답은 어떤 필드가 왜 틀렸는지 알려 줍니다.
const invalid: unknown = {
  id: "B-1001",
  customerId: "",
  amount: -1,
  status: "unknown",
  items: [],
};
const failed = OrderSchema.safeParse(invalid);
if (!failed.success) {
  for (const issue of failed.error.issues) {
    console.log("오류:", issue.path.join(".") || "(root)", issue.message);
  }
}

// parse 는 실패 시 예외를 던집니다. 경계에서 한 번만 쓰고, 내부에서는 타입을 신뢰합니다.
function parseOrder(input: unknown): Order {
  return OrderSchema.parse(input);
}

try {
  parseOrder(invalid);
} catch (error) {
  if (error instanceof z.ZodError) {
    console.log("ZodError 이슈 수:", error.issues.length);
  }
}

// 스키마에서 파생한 타입은 런타임 검증과 자동으로 일치합니다.
const validOrder: Order = {
  id: "A-1002",
  customerId: "C-02",
  amount: 8500,
  status: "shipped",
  items: [{ sku: "MS-01", quantity: 1 }],
};
console.log("타입이 맞는 객체:", OrderSchema.safeParse(validOrder).success);

// @ts-expect-error — status 는 스키마의 enum 값만 허용합니다
const badStatus: OrderStatus = "refunded";
void badStatus;

// 스키마 일부를 재사용해 다른 응답 타입을 만들 수 있습니다.
const OrderSummarySchema = OrderSchema.pick({ id: true, amount: true, status: true });
type OrderSummary = z.infer<typeof OrderSummarySchema>;
const summary: OrderSummary = { id: "A-1001", amount: 36000, status: "paid" };
console.log("요약 스키마:", OrderSummarySchema.safeParse(summary).success);
