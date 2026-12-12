// 판별 유니온 웹훅 검증과 exhaustive 처리
import { z } from "zod";

const OrderCreatedSchema = z.object({
  type: z.literal("order.created"),
  data: z.object({
    orderId: z.string(),
    amount: z.number().nonnegative(),
  }),
});

const OrderShippedSchema = z.object({
  type: z.literal("order.shipped"),
  data: z.object({
    orderId: z.string(),
    trackingNumber: z.string().min(1),
  }),
});

const CouponUsedSchema = z.object({
  type: z.literal("coupon.used"),
  data: z.object({
    code: z.string().min(1),
    discount: z.number().nonnegative(),
  }),
});

const WebhookSchema = z.discriminatedUnion("type", [
  OrderCreatedSchema,
  OrderShippedSchema,
  CouponUsedSchema,
]);

type Webhook = z.infer<typeof WebhookSchema>;

function handle(webhook: Webhook): string {
  switch (webhook.type) {
    case "order.created":
      return `주문 생성 ${webhook.data.orderId} (${webhook.data.amount}원)`;
    case "order.shipped":
      return `배송 시작 ${webhook.data.orderId} (${webhook.data.trackingNumber})`;
    case "coupon.used":
      return `쿠폰 사용 ${webhook.data.code} (${webhook.data.discount}원)`;
    default: {
      const exhaustive: never = webhook;
      return exhaustive;
    }
  }
}

const payloads: unknown[] = [
  { type: "order.created", data: { orderId: "A-1001", amount: 36000 } },
  { type: "order.shipped", data: { orderId: "A-1001", trackingNumber: "TRK-7788" } },
  { type: "coupon.used", data: { code: "WELCOME10", discount: 5000 } },
  { type: "order.cancelled", data: { orderId: "A-1001" } },
  { type: "order.shipped", data: { orderId: "A-1001" } },
];

for (const payload of payloads) {
  const parsed = WebhookSchema.safeParse(payload);
  if (parsed.success) {
    console.log("처리:", handle(parsed.data));
  } else {
    const first = parsed.error.issues[0];
    console.log("거부:", first?.path.join(".") || "(root)", first?.message);
  }
}

// 스키마에서 파생한 타입은 판별 필드로 정확히 좁혀집니다.
function isOrderEvent(event: Webhook): event is Extract<Webhook, { type: "order.created" }> {
  return event.type === "order.created";
}

const sample: Webhook = { type: "order.created", data: { orderId: "A-1002", amount: 8500 } };
if (isOrderEvent(sample)) {
  console.log("주문 이벤트 금액:", sample.data.amount);
}

// @ts-expect-error — type 이 없으면 판별 유니온에 맞지 않습니다
const missingType: Webhook = { data: { orderId: "A-1001", amount: 1000 } };
void missingType;
