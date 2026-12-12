// 예제 2: 동시성 제한 mapLimit

async function mapLimit<T, R>(
  items: readonly T[],
  limit: number,
  fn: (item: T) => Promise<R>,
): Promise<R[]> {
  if (limit <= 0) throw new RangeError("limit > 0");
  const results = new Array<R>(items.length);
  let next = 0;

  async function worker(): Promise<void> {
    while (true) {
      const index = next++;
      if (index >= items.length) return;
      results[index] = await fn(items[index]!);
    }
  }

  const workers = Array.from(
    { length: Math.min(limit, items.length) },
    () => worker(),
  );
  await Promise.all(workers);
  return results;
}

let active = 0;
let maxActive = 0;

const results = await mapLimit([1, 2, 3, 4, 5], 2, async (n) => {
  active++;
  maxActive = Math.max(maxActive, active);
  await Promise.resolve();
  active--;
  return n * 10;
});

console.log("results:", results);
console.log("maxActive:", maxActive);

export {};
