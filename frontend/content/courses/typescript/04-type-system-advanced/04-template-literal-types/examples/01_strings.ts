// 템플릿 리터럴 타입: 문자열을 타입으로 조립하고 분해하기
export {};

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

// 문자열 리터럴을 템플릿에 넣으면 새 리터럴 타입이 됩니다.
type EventName = "created" | "shipped" | "cancelled";
type HandlerName = `on${Capitalize<EventName>}`;
type _t1 = Expect<Equal<HandlerName, "onCreated" | "onShipped" | "onCancelled">>;

const handlers: Record<HandlerName, string> = {
  onCreated: "주문 생성 처리",
  onShipped: "배송 시작 처리",
  onCancelled: "취소 처리",
};
console.log("핸들러:", handlers.onCreated, handlers.onShipped);

// 내장 문자열 조작 타입
type Upper = Uppercase<"order">;       // "ORDER"
type Lower = Lowercase<"ORDER">;       // "order"
type Cap = Capitalize<"order">;        // "Order"
type Uncap = Uncapitalize<"Order">;    // "order"
const upper: Upper = "ORDER";
const lower: Lower = "order";
const cap: Cap = "Order";
const uncap: Uncap = "order";
console.log("문자열 조작:", upper, lower, cap, uncap);

// 여러 유니온을 넣으면 조합이 만들어집니다(곱집합).
type Locale = "ko" | "en";
type Direction = "ltr" | "rtl";
type LocalizedKey = `${Locale}-${Direction}`;
type _t2 = Expect<Equal<LocalizedKey, "ko-ltr" | "ko-rtl" | "en-ltr" | "en-rtl">>;
const keys: LocalizedKey[] = ["ko-ltr", "en-rtl"];
console.log("로케일 키:", keys);

// 숫자·불리언도 문자열로 변환되어 템플릿에 들어갑니다.
type Version = `v${number}`;
type Flag = `flag-${boolean}`;
const version: Version = "v7";
const flag: Flag = "flag-true";
// @ts-expect-error — 숫자 부분이 숫자 리터럴이 아닙니다
const badVersion: Version = "v-seven";
void badVersion;
console.log("버전:", version, "플래그:", flag);

// 접두사 규칙을 타입으로 강제합니다.
type CssVariable = `--${string}`;
function cssVar(name: CssVariable): string {
  return `var(${name})`;
}
console.log("CSS 변수:", cssVar("--brand-color"));
// @ts-expect-error — -- 로 시작하지 않습니다
cssVar("brand-color");

// 리터럴 유니온을 키로 쓰는 객체도 템플릿으로 이름을 만들 수 있습니다.
type Size = "sm" | "md" | "lg";
type SizeClass = `btn-${Size}`;
const sizes: SizeClass[] = ["btn-sm", "btn-md", "btn-lg"];
// @ts-expect-error — btn-xl 은 Size 에 없습니다
const badSize: SizeClass = "btn-xl";
void badSize;
console.log("버튼 클래스:", sizes.join(" "));

// as const 로 만든 배열에서 요소 유니온을 얻고 템플릿에 넣습니다.
const CHANNELS = ["web", "app", "store"] as const;
type Channel = (typeof CHANNELS)[number];
type ChannelEvent = `${Channel}:order-created`;
const channelEvent: ChannelEvent = "app:order-created";
console.log("채널 이벤트:", channelEvent);

// 템플릿 리터럴 타입은 컴파일 시점에만 존재합니다. 런타임 문자열 검증은 별도입니다.
const runtimeValue: string = "anything";
const looksLikeVersion = /^v\d+$/.test(runtimeValue);
console.log("런타임 검사 결과:", looksLikeVersion);
