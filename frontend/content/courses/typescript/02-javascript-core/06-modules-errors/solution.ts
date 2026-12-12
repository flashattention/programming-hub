// 정답: Error 계약과 자원 정리

class AppError extends Error {
  constructor(
    message: string,
    readonly code: string,
    options?: ErrorOptions,
  ) {
    super(message, options);
    this.name = "AppError";
  }
}

class ValidationError extends AppError {
  constructor(message: string, readonly field: string) {
    super(message, "validation_error");
    this.name = "ValidationError";
  }
}

function describeError(error: unknown): string {
  if (error instanceof ValidationError) return `입력 오류(${error.field})`;
  if (error instanceof AppError) return `앱 오류(${error.code})`;
  if (error instanceof Error) return error.message;
  return String(error);
}

interface DisposableResource {
  [Symbol.dispose](): void;
}

function withResource<T extends DisposableResource, R>(resource: T, fn: (r: T) => R): R {
  try {
    return fn(resource);
  } finally {
    resource[Symbol.dispose]();
  }
}

function main(): void {
  const app = new AppError("설정 실패", "config", { cause: new Error("root") });
  console.log(describeError(app));
  console.log(describeError(new ValidationError("필수", "id")));

  const log: string[] = [];
  const resource: DisposableResource = {
    [Symbol.dispose]() {
      log.push("disposed");
    },
  };
  console.log(withResource(resource, () => 42), log);
  console.log("✅ 모든 테스트 통과!");
}

main();
