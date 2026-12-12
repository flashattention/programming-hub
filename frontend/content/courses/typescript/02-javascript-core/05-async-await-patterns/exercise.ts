// 과제: 동시성 패턴을 완성하세요.
//
// 1) mapLimit(items, limit, fn)
//    - 입력 순서를 유지하고, 동시에 최대 limit개만 실행
//    - limit <= 0 이면 RangeError
// 2) summarizeSettled(promises)
//    - allSettled 결과를 { fulfilled: number, rejected: number, values: T[] }로 요약
//    - values는 성공한 값만 입력 순서대로
// 3) withTimeout(task, ms)
//    - ms 안에 끝나지 않으면 DOMException("timeout", "TimeoutError")로 거부
//    - 타이머는 finally에서 정리

async function mapLimit<T, R>(
  items: readonly T[],
  limit: number,
  fn: (item: T) => Promise<R>,
): Promise<R[]> {
  // TODO
  void items;
  void limit;
  void fn;
  return [];
}

async function summarizeSettled<T>(
  promises: readonly Promise<T>[],
): Promise<{ fulfilled: number; rejected: number; values: T[] }> {
  // TODO
  void promises;
  return { fulfilled: 0, rejected: 0, values: [] };
}

async function withTimeout<T>(task: Promise<T>, ms: number): Promise<T> {
  // TODO
  void ms;
  return task;
}

async function main(): Promise<void> {
  try {
    const results = await mapLimit([1, 2, 3, 4, 5], 2, async (n) => n * 10);
    if (JSON.stringify(results) !== JSON.stringify([10, 20, 30, 40, 50])) {
      throw new Error(`mapLimit 결과가 다릅니다: ${JSON.stringify(results)}`);
    }

    let active = 0;
    let maxActive = 0;
    await mapLimit([1, 2, 3, 4, 5, 6], 3, async () => {
      active++;
      maxActive = Math.max(maxActive, active);
      await Promise.resolve();
      active--;
      return 0;
    });
    if (maxActive > 3) throw new Error(`동시성이 ${maxActive}까지 올라갔습니다`);

    let rangeError = false;
    try {
      await mapLimit([1], 0, async (n) => n);
    } catch (error) {
      rangeError = error instanceof RangeError;
    }
    if (!rangeError) throw new Error("limit <= 0 은 RangeError여야 합니다");

    const summary = await summarizeSettled([
      Promise.resolve(1),
      Promise.reject(new Error("x")),
      Promise.resolve(3),
    ]);
    if (summary.fulfilled !== 2 || summary.rejected !== 1) {
      throw new Error(`settled 요약이 다릅니다: ${JSON.stringify(summary)}`);
    }
    if (JSON.stringify(summary.values) !== JSON.stringify([1, 3])) {
      throw new Error(`values가 다릅니다: ${JSON.stringify(summary.values)}`);
    }

    const fast = await withTimeout(Promise.resolve("ok"), 1000);
    if (fast !== "ok") throw new Error("withTimeout 성공 값이 다릅니다");

    try {
      await withTimeout(new Promise<string>(() => {}), 1);
      throw new Error("타임아웃이 발생해야 합니다");
    } catch (error) {
      if (!(error instanceof DOMException) || error.name !== "TimeoutError") {
        throw new Error(`TimeoutError가 아닙니다: ${String(error)}`);
      }
    }

    console.log("✅ 모든 테스트 통과!");
  } catch (error) {
    console.log(
      `❌ 아직 통과하지 못했습니다: ${error instanceof Error ? error.message : error}`,
    );
    process.exitCode = 1;
  }
}

await main();

export {};
