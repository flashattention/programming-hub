// keyof + 인덱스 접근으로 이벤트 이름과 페이로드를 연결하기
export {};

type EventMap = {
  "order.created": { id: string; amount: number };
  "order.shipped": { id: string; trackingNumber: string };
  "coupon.used": { code: string; discount: number };
};

type Handler<K extends keyof EventMap> = (payload: EventMap[K]) => void;

class TypedEmitter {
  #handlers = new Map<keyof EventMap, Array<(payload: unknown) => void>>();

  on<K extends keyof EventMap>(event: K, handler: Handler<K>): () => void {
    const list = this.#handlers.get(event) ?? [];
    list.push(handler as unknown as (payload: unknown) => void);
    this.#handlers.set(event, list);
    return () => {
      const current = this.#handlers.get(event) ?? [];
      this.#handlers.set(
        event,
        current.filter((item) => item !== (handler as unknown as (payload: unknown) => void)),
      );
    };
  }

  emit<K extends keyof EventMap>(event: K, payload: EventMap[K]): number {
    const list = this.#handlers.get(event) ?? [];
    for (const handler of list) handler(payload);
    return list.length;
  }
}

const emitter = new TypedEmitter();

emitter.on("order.created", (payload) => {
  // payload 는 EventMap["order.created"] 로 추론됩니다.
  console.log(`주문 생성: ${payload.id}, ${payload.amount.toLocaleString()}원`);
});

emitter.on("order.shipped", (payload) => {
  console.log(`배송 시작: ${payload.id}, 운송장 ${payload.trackingNumber}`);
});

const created = emitter.emit("order.created", { id: "A-1001", amount: 36000 });
const shipped = emitter.emit("order.shipped", { id: "A-1001", trackingNumber: "TRK-7788" });
console.log("호출된 핸들러 수:", created, shipped);

// @ts-expect-error — "order.paid" 는 EventMap 의 키가 아닙니다
emitter.emit("order.paid", { id: "A-1001" });

// @ts-expect-error — order.shipped 페이로드에 trackingNumber 가 없습니다
emitter.emit("order.shipped", { id: "A-1001" });

// @ts-expect-error — 핸들러 매개변수 타입도 이벤트에 맞아야 합니다
emitter.on("order.created", (payload: { id: number }) => console.log(payload));

const unsubscribe = emitter.on("coupon.used", (payload) => {
  console.log(`쿠폰 사용: ${payload.code}, ${payload.discount}원 할인`);
});
emitter.emit("coupon.used", { code: "WELCOME10", discount: 5000 });
unsubscribe();
emitter.emit("coupon.used", { code: "WELCOME10", discount: 5000 });
