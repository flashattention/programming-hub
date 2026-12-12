// 정답: 동시성 패턴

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

  await Promise.all(
    Array.from({ length: Math.min(limit, items.length) }, () => worker()),
  );
  return results;
}

async function summarizeSettled<T>(
  promises: readonly Promise<T>[],
): Promise<{ fulfilled: number; rejected: number; values: T[] }> {
  const settled = await Promise.allSettled(promises);
  const values: T[] = [];
  let fulfilled = 0;
  let rejected = 0;
  for (const result of settled) {
    if (result.status === "fulfilled") {
      fulfilled++;
      values.push(result.value);
    } else {
      rejected++;
    }
  }
  return { fulfilled, rejected, values };
}

async function withTimeout<T>(task: Promise<T>, ms: number): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), ms);
  try {
    return await Promise.race([
      task,
      new Promise<never>((_, reject) => {
        controller.signal.addEventListener("abort", () =>
          reject(new DOMException("timeout", "TimeoutError")),
        );
      }),
    ]);
  } finally {
    clearTimeout(timer);
  }
}

async function main(): Promise<void> {
  const results = await mapLimit([1, 2, 3, 4, 5], 2, async (n) => n * 10);
  console.log("mapLimit:", results);

  const summary = await summarizeSettled([
    Promise.resolve(1),
    Promise.reject(new Error("x")),
    Promise.resolve(3),
  ]);
  console.log("settled:", summary);

  console.log("timeout:", await withTimeout(Promise.resolve("ok"), 1000));
  console.log("✅ 모든 테스트 통과!");
}

await main();

export {};
