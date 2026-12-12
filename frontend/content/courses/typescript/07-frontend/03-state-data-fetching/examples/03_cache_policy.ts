// 캐시 정책: 신선도·태그 무효화·stale-while-revalidate
type Entry<T> = {
  value: T;
  tags: string[];
  updatedAt: number;
  ttl: number;
};

type CacheLookup<T> =
  | { state: "miss" }
  | { state: "fresh"; value: T }
  | { state: "stale"; value: T };

// 1. TTL 과 태그를 함께 가진 작은 캐시. 태그 단위로 한 번에 무효화합니다.
class TagCache {
  private entries = new Map<string, Entry<unknown>>();

  set<T>(key: string, value: T, options: { tags: string[]; ttl: number; now: number }): void {
    this.entries.set(key, { value, tags: options.tags, updatedAt: options.now, ttl: options.ttl });
  }

  get<T>(key: string, now: number): CacheLookup<T> {
    const entry = this.entries.get(key);
    if (!entry) return { state: "miss" };
    const age = now - entry.updatedAt;
    return age <= entry.ttl
      ? { state: "fresh", value: entry.value as T }
      : { state: "stale", value: entry.value as T };
  }

  invalidateTag(tag: string): number {
    let removed = 0;
    for (const [key, entry] of this.entries) {
      if (entry.tags.includes(tag)) {
        this.entries.delete(key);
        removed += 1;
      }
    }
    return removed;
  }

  get size(): number {
    return this.entries.size;
  }
}

const cache = new TagCache();
cache.set("orders:paid", [{ id: "A-1001" }], { tags: ["orders"], ttl: 1_000, now: 0 });
cache.set("customers:C-01", { name: "김민수" }, { tags: ["customers"], ttl: 5_000, now: 0 });

console.log("now=0:", cache.get("orders:paid", 0));       // fresh
console.log("now=1500:", cache.get("orders:paid", 1_500)); // stale
console.log("now=6000:", cache.get("customers:C-01", 6_000)); // stale

// 2. 태그 무효화: 주문 데이터만 지웁니다.
const removed = cache.invalidateTag("orders");
console.log("무효화된 주문 캐시:", removed, "| 남은 캐시:", cache.size);

// 3. stale-while-revalidate 정책: stale 값을 먼저 보여 주고 백그라운드에서 갱신합니다.
type Fetcher<T> = () => Promise<T>;

async function staleWhileRevalidate<T>(
  cache: TagCache,
  key: string,
  now: number,
  fetcher: Fetcher<T>,
  options: { tags: string[]; ttl: number },
): Promise<{ value: T; source: "fresh" | "stale" | "network" }> {
  const hit = cache.get<T>(key, now);
  if (hit.state === "fresh") return { value: hit.value, source: "fresh" };

  if (hit.state === "stale") {
    void fetcher().then((value) => {
      cache.set(key, value, { ...options, now });
    });
    return { value: hit.value, source: "stale" };
  }

  const value = await fetcher();
  cache.set(key, value, { ...options, now });
  return { value, source: "network" };
}

let calls = 0;
const fetchOrders = async (): Promise<string[]> => {
  calls += 1;
  return [`주문-${calls}`];
};

const fresh = await staleWhileRevalidate(cache, "orders:list", 0, fetchOrders, { tags: ["orders"], ttl: 1_000 });
const stale = await staleWhileRevalidate(cache, "orders:list", 2_000, fetchOrders, { tags: ["orders"], ttl: 1_000 });
await Promise.resolve();

console.log("첫 조회:", fresh.source, fresh.value);
console.log("stale 조회:", stale.source, stale.value, "| 네트워크 호출:", calls);

export {};
