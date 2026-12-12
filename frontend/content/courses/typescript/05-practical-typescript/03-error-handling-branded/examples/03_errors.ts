// 에러 분류: 예외를 도메인 오류와 HTTP 응답으로 매핑하기
export {};

type ErrorCode = "NOT_FOUND" | "VALIDATION" | "CONFLICT" | "INTERNAL";

class AppError extends Error {
  readonly code: ErrorCode;
  readonly status: number;
  readonly details?: unknown;

  constructor(
    message: string,
    options: { code: ErrorCode; status: number; details?: unknown; cause?: unknown },
  ) {
    super(message, { cause: options.cause });
    this.name = new.target.name;
    this.code = options.code;
    this.status = options.status;
    this.details = options.details;
  }
}

class NotFoundError extends AppError {
  constructor(resource: string, id: string) {
    super(`${resource} ${id}를 찾을 수 없습니다`, { code: "NOT_FOUND", status: 404 });
  }
}

class ValidationError extends AppError {
  constructor(message: string, details: unknown) {
    super(message, { code: "VALIDATION", status: 400, details });
  }
}

class ConflictError extends AppError {
  constructor(message: string, cause?: unknown) {
    super(message, { code: "CONFLICT", status: 409, cause });
  }
}

function isAppError(error: unknown): error is AppError {
  return error instanceof AppError;
}

type HttpErrorResponse = {
  status: number;
  body: { code: string; message: string; details?: unknown };
};

function toHttpResponse(error: unknown): HttpErrorResponse {
  if (isAppError(error)) {
    return {
      status: error.status,
      body: { code: error.code, message: error.message, details: error.details },
    };
  }
  // 알 수 없는 오류는 내부 정보를 노출하지 않습니다.
  return { status: 500, body: { code: "INTERNAL", message: "서버 오류가 발생했습니다" } };
}

function findOrder(id: string): { id: string } {
  if (id !== "A-1001") throw new NotFoundError("주문", id);
  return { id };
}

try {
  findOrder("A-1001");
  findOrder("A-9999");
} catch (error) {
  console.log("404 응답:", toHttpResponse(error));
}

try {
  throw new ValidationError("입력이 올바르지 않습니다", { amount: "양수여야 합니다" });
} catch (error) {
  console.log("400 응답:", toHttpResponse(error));
}

try {
  throw new Error("DB 연결 실패");
} catch (error) {
  console.log("500 응답:", toHttpResponse(error));
}

// cause 로 원인을 보존합니다.
try {
  try {
    throw new Error("connection refused");
  } catch (cause) {
    throw new ConflictError("재고 동기화에 실패했습니다", cause);
  }
} catch (error) {
  if (isAppError(error)) {
    console.log("cause:", (error.cause as Error).message);
    console.log("name:", error.name, "code:", error.code);
  }
}

// 판별 유니온으로 오류를 값으로 표현할 수도 있습니다.
type DomainError =
  | { type: "not_found"; id: string }
  | { type: "validation"; field: string; message: string }
  | { type: "conflict"; currentVersion: number };

function describe(error: DomainError): string {
  switch (error.type) {
    case "not_found":
      return `${error.id} 없음`;
    case "validation":
      return `${error.field}: ${error.message}`;
    case "conflict":
      return `버전 충돌 (현재 ${error.currentVersion})`;
    default: {
      const exhaustive: never = error;
      return exhaustive;
    }
  }
}

console.log("도메인 오류:", describe({ type: "validation", field: "amount", message: "양수여야 합니다" }));
