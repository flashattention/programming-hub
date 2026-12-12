// EventEmitter 와 스트림의 백프레셔
import { EventEmitter, once } from "node:events";
import { Readable, Transform, Writable } from "node:stream";
import { pipeline } from "node:stream/promises";

// 1. 이벤트 이름과 payload 를 타입으로 묶으면 오타와 누락을 컴파일 단계에서 잡습니다.
type OrderEventMap = {
  "order.paid": { orderId: string; amount: number };
  "order.shipped": { orderId: string; carrier: string };
};

class TypedBus {
  private emitter = new EventEmitter();

  on<K extends keyof OrderEventMap>(event: K, listener: (payload: OrderEventMap[K]) => void): () => void {
    this.emitter.on(event, listener);
    return () => this.emitter.off(event, listener);
  }

  once<K extends keyof OrderEventMap>(event: K): Promise<[OrderEventMap[K]]> {
    return once(this.emitter, event) as Promise<[OrderEventMap[K]]>;
  }

  emit<K extends keyof OrderEventMap>(event: K, payload: OrderEventMap[K]): boolean {
    return this.emitter.emit(event, payload);
  }

  listenerCount(event: keyof OrderEventMap): number {
    return this.emitter.listenerCount(event);
  }
}

const bus = new TypedBus();
const off = bus.on("order.paid", (payload) => {
  console.log("결제 이벤트:", payload.orderId, payload.amount);
});
bus.emit("order.paid", { orderId: "A-1001", amount: 36000 });
off();
bus.emit("order.paid", { orderId: "A-1002", amount: 12500 });
console.log("구독 해제 후 리스너 수:", bus.listenerCount("order.paid"));

// once 는 첫 이벤트만 기다립니다. 이벤트가 영원히 오지 않으면 Promise 도 끝나지 않으므로
// 실무에서는 AbortSignal 을 함께 넘겨 타임아웃을 둡니다.
const shipped = bus.once("order.shipped");
bus.emit("order.shipped", { orderId: "A-1001", carrier: "CJ" });
const [shipment] = await shipped;
console.log("첫 배송 이벤트:", shipment.carrier);

// 2. 스트림: 줄 단위 JSONL 을 객체로 바꾸며 처리합니다.
//    한 번에 모두 메모리에 올리지 않고, 소비자가 느리면 생산자도 멈춥니다(백프레셔).
const lines = Array.from({ length: 200 }, (_, i) =>
  JSON.stringify({ id: `A-${1000 + i}`, amount: (i + 1) * 100 }),
);

const source = Readable.from(lines);
let maxBuffered = 0;
source.on("data", () => {
  maxBuffered = Math.max(maxBuffered, source.readableLength);
});

const parse = new Transform({
  objectMode: true,
  transform(line: string, _encoding, callback) {
    try {
      callback(null, JSON.parse(line) as { id: string; amount: number });
    } catch (error) {
      callback(error as Error);
    }
  },
});

let processed = 0;
let total = 0;
const slowSink = new Writable({
  objectMode: true,
  highWaterMark: 2,
  write(row: { id: string; amount: number }, _encoding, callback) {
    processed += 1;
    total += row.amount;
    // 느린 소비자를 흉내 냅니다. 실제로는 DB 쓰기나 네트워크 전송이 여기에 해당합니다.
    setImmediate(callback);
  },
});

await pipeline(source, parse, slowSink);
console.log("처리한 행:", processed, "합계:", total);
console.log("소스 버퍼 최대 길이:", maxBuffered, "(작을수록 백프레셔가 잘 동작)");

// 3. async iteration 은 chunk 단위로 읽습니다. 루프 안에서 await 하면 그동안 읽기를 멈춥니다.
const chunks: string[] = [];
for await (const chunk of Readable.from(["주문", " 로그", " 처리"])) {
  chunks.push(String(chunk));
}
console.log("async iteration:", chunks.join(""));
