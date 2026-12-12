// 예제 3: AbortController와 타임아웃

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

const fast = await withTimeout(Promise.resolve("ok"), 1000);
console.log("fast:", fast);

try {
  await withTimeout(new Promise<string>(() => {}), 1);
} catch (error) {
  const name = error instanceof DOMException ? error.name : "unknown";
  console.log("timeout error:", name);
}

const controller = new AbortController();
controller.abort();
console.log("aborted:", controller.signal.aborted);

export {};
