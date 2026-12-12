// 모듈 보강(module augmentation): 기존 모듈의 타입을 확장하기
import type { Logger } from "./support/logger.ts";

declare module "./support/logger.ts" {
  interface Logger {
    debug?(message: string): void;
  }
}

const logger: Logger = {
  info: (message) => console.log("[info]", message),
  debug: (message) => console.log("[debug]", message),
};

logger.info("주문 처리 시작");
logger.debug?.("재고 확인 중");

// 보강된 타입은 같은 모듈을 가져오는 다른 파일에도 적용됩니다.
// 전역을 오염시키지 않고 필요한 모듈에만 확장을 더하는 것이 장점입니다.

const callMissingMethod = () => {
  // @ts-expect-error — 보강된 Logger 에는 warn 이 없습니다
  logger.warn("경고");
};
void callMissingMethod;
