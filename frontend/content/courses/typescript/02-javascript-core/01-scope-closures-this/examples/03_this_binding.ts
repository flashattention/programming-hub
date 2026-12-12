// this 는 "어떻게 호출했는가"로 정해집니다
export {};

type Named = { name: string };

// this 의 타입을 첫 번째 자리에 적을 수 있습니다(실제 매개변수가 아니며 실행 전에 지워집니다).
function whoAmI(this: Named | undefined): string {
  return this === undefined ? "this 는 undefined" : `this 는 ${this.name}`;
}

// --- 같은 함수, 네 가지 호출 방식 ---
console.log("--- 호출 방식에 따른 this ---");
const shop = { name: "허브 문구", whoAmI };
const cafe = { name: "허브 카페", whoAmI };

console.log("메서드 호출 shop.whoAmI() :", shop.whoAmI());
console.log("메서드 호출 cafe.whoAmI() :", cafe.whoAmI());
console.log("call 로 지정              :", whoAmI.call({ name: "임시 객체" }));
const bound = whoAmI.bind({ name: "bind 로 고정" });
console.log("bind 한 함수              :", bound());
const detached = shop.whoAmI as () => string; // 함수만 꺼냄 (as 로 this 타입 검사를 끕니다)
console.log("그냥 호출                 :", detached());

// --- 사라지는 this: 메서드를 떼어 내 넘기기 ---
console.log("\n--- 떼어 낸 메서드 ---");
const logger = {
  prefix: "[주문]",
  lines: [] as string[],
  log(message: string): void {
    this.lines.push(`${this.prefix} ${message}`);
  },
};

logger.log("결제 완료"); // 정상: this 는 logger
const messages = ["배송 준비", "배송 시작"];

try {
  messages.forEach(logger.log); // forEach 는 넘겨받은 함수를 "그냥 호출"합니다
} catch (error) {
  console.log("forEach(logger.log) 실패 →", (error as Error).message);
}
console.log("타입 검사는 통과했지만 실행 중에 실패했습니다.");

// 해결 1: 화살표 함수로 감싸 메서드 호출 형태를 유지
messages.forEach((message) => logger.log(message));
// 해결 2: bind 로 this 를 고정한 새 함수
const boundLog = logger.log.bind(logger);
boundLog("배송 완료");
console.log("기록된 줄:", logger.lines);

// 해결 3: this 를 쓰지 않고 클로저로 상태를 붙잡기
function createLogger(prefix: string) {
  const lines: string[] = [];
  return {
    log: (message: string): void => {
      lines.push(`${prefix} ${message}`);
    },
    lines: () => [...lines],
  };
}
const csLogger = createLogger("[문의]");
["접수", "답변 완료"].forEach(csLogger.log); // 떼어 내 넘겨도 동작합니다
console.log("클로저 로거:", csLogger.lines());

// --- 화살표 함수는 바깥의 this 를 그대로 씁니다 ---
console.log("\n--- 화살표 함수의 this ---");
const cart = {
  owner: "김하늘",
  items: ["키보드", "마우스"],
  labels(): string[] {
    // 콜백이 화살표 함수라서 labels 의 this(cart)를 이어받습니다.
    return this.items.map((item) => `${this.owner}: ${item}`);
  },
  labelsBroken(): string[] {
    // 콜백이 일반 함수이면 자기만의 this 를 갖고, map 은 그것을 undefined 로 호출합니다.
    return this.items.map(function (this: { owner: string } | undefined, item) {
      return `${this?.owner ?? "(this 없음)"}: ${item}`;
    });
  },
};
console.log("화살표 콜백:", cart.labels());
console.log("일반 함수 콜백:", cart.labelsBroken());

// 화살표 함수의 this 는 call/bind 로도 바뀌지 않습니다.
function makeArrow(this: Named) {
  return () => this.name;
}
const arrow = makeArrow.call({ name: "만들어진 곳의 this" });
console.log("arrow.call(다른 객체) →", arrow.call({ name: "무시됨" }));
