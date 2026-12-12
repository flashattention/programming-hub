// 리스너 누수와 캐시 증가 관찰하기
import { EventEmitter } from "node:events";

// 1. 요청마다 리스너를 등록하고 해제하지 않으면 리스너 배열이 계속 자랍니다.
const bus = new EventEmitter();
const payload = { id: "A-1001", note: "x".repeat(10_000) };

for (let i = 0; i < 100; i += 1) {
  // payload 를 클로저로 붙잡는 리스너
  bus.on("order.paid", () => {
    void payload.note.length;
  });
}
console.log("해제 전 리스너 수:", bus.listenerCount("order.paid"));

// 2. 해제 함수를 반환하는 구독 패턴을 쓰면 정리를 빠뜨리기 어렵습니다.
function subscribe(event: string, handler: () => void): () => void {
  bus.on(event, handler);
  return () => bus.off(event, handler);
}
const unsubscribe = subscribe("order.shipped", () => {});
unsubscribe();
console.log("해제 후 shipped 리스너 수:", bus.listenerCount("order.shipped"));

bus.removeAllListeners("order.paid");
console.log("정리 후 paid 리스너 수:", bus.listenerCount("order.paid"));

// 3. 크기 제한이 없는 Map 캐시는 키가 늘수록 메모리도 늘어납니다.
class LruCache<K, V> {
  private map = new Map<K, V>();

  constructor(private readonly maxSize: number) {}

  get(key: K): V | undefined {
    if (!this.map.has(key)) return undefined;
    const value = this.map.get(key) as V;
    // 최근 사용으로 순서를 갱신합니다. Map 은 삽입 순서를 유지합니다.
    this.map.delete(key);
    this.map.set(key, value);
    return value;
  }

  set(key: K, value: V): void {
    if (this.map.has(key)) this.map.delete(key);
    this.map.set(key, value);
    if (this.map.size > this.maxSize) {
      const oldest = this.map.keys().next();
      if (!oldest.done) this.map.delete(oldest.value);
    }
  }

  get size(): number {
    return this.map.size;
  }
}

const cache = new LruCache<string, number>(3);
for (let i = 1; i <= 5; i += 1) cache.set(`order:${i}`, i);
console.log("LRU 크기:", cache.size, "| 1번(제거됨):", cache.get("order:1"), "| 5번(보존):", cache.get("order:5"));

// 4. WeakMap 은 객체 키가 다른 곳에서 참조되지 않으면 GC 대상이 됩니다.
//    크기를 셀 수 없고 순회할 수 없으므로, "부가 메타데이터"에 적합합니다.
const metadata = new WeakMap<object, { seenAt: number }>();
const key = { id: "A-1001" };
metadata.set(key, { seenAt: Date.now() });
console.log("WeakMap 조회:", metadata.get(key)?.seenAt !== undefined, "| has:", metadata.has(key));

// 5. 힙 사용량은 참고 지표입니다. 정확한 누수 판단은 힙 스냅샷 비교로 합니다.
const heapMb = process.memoryUsage().heapUsed / 1024 / 1024;
console.log("heapUsed(MB):", Math.round(heapMb * 10) / 10);
