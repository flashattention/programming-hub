// 예제 1: Error 서브클래스·cause·자원 정리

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

try {
  JSON.parse("{");
} catch (error) {
  const wrapped = new AppError("설정 파싱 실패", "config_parse", { cause: error });
  console.log(describeError(wrapped));
  console.log("cause:", wrapped.cause instanceof Error ? wrapped.cause.name : "?");
}

console.log(describeError(new ValidationError("필수", "id")));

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

const log: string[] = [];
const resource: DisposableResource = {
  [Symbol.dispose]() {
    log.push("disposed");
  },
};

console.log(withResource(resource, () => "work"));
console.log("log:", log);
