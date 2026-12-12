// 과제: Error 계약과 자원 정리를 완성하세요.
//
// 1) AppError(message, code, options?) — Error 상속, name="AppError", code 보존
// 2) ValidationError(message, field) — AppError 상속, code="validation_error", name="ValidationError"
// 3) describeError(error: unknown): string
//    - ValidationError → "입력 오류(field)"
//    - AppError → "앱 오류(code)"
//    - Error → message
//    - 그 외 → String(error)
// 4) withResource(resource, fn)
//    - fn 실행 후 항상 resource[Symbol.dispose]() 호출
//    - fn이 던진 예외는 그대로 전파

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
  // TODO
  void error;
  return "";
}

interface DisposableResource {
  [Symbol.dispose](): void;
}

function withResource<T extends DisposableResource, R>(resource: T, fn: (r: T) => R): R {
  // TODO
  void resource;
  return fn(resource);
}

function main(): void {
  try {
    const cause = new SyntaxError("bad json");
    const app = new AppError("설정 실패", "config", { cause });
    if (app.name !== "AppError" || app.code !== "config" || app.cause !== cause) {
      throw new Error("AppError 필드가 다릅니다");
    }

    const validation = new ValidationError("필수", "id");
    if (!(validation instanceof AppError)) throw new Error("상속이 아닙니다");
    if (validation.code !== "validation_error") throw new Error("code가 다릅니다");

    if (describeError(validation) !== "입력 오류(id)") throw new Error("Validation 설명 오류");
    if (describeError(app) !== "앱 오류(config)") throw new Error("App 설명 오류");
    if (describeError(new Error("boom")) !== "boom") throw new Error("Error 설명 오류");
    if (describeError("plain") !== "plain") throw new Error("문자열 설명 오류");

    const log: string[] = [];
    const resource: DisposableResource = {
      [Symbol.dispose]() {
        log.push("disposed");
      },
    };
    const value = withResource(resource, () => 42);
    if (value !== 42 || log.join(",") !== "disposed") throw new Error("정리 오류");

    log.length = 0;
    try {
      withResource(resource, () => {
        throw new Error("inside");
      });
    } catch (error) {
      if (!(error instanceof Error) || error.message !== "inside") {
        throw new Error("예외가 전파되지 않았습니다");
      }
    }
    if (log.join(",") !== "disposed") throw new Error("예외 시 정리 누락");

    console.log("✅ 모든 테스트 통과!");
  } catch (error) {
    console.log(
      `❌ 아직 통과하지 못했습니다: ${error instanceof Error ? error.message : error}`,
    );
    process.exitCode = 1;
  }
}

main();
