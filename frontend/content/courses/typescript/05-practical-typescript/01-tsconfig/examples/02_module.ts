// 모듈 해석과 타입 전용 import
import { basename, join } from "node:path";
import type { Stats } from "node:fs";

const path = join("/srv", "orders", "A-1001.json");
console.log("경로:", path);
console.log("파일 이름:", basename(path));

// import type 은 런타임 코드를 만들지 않습니다. 타입 위치에서만 씁니다.
function describeSize(stats: Pick<Stats, "size">): string {
  return `${stats.size} bytes`;
}
console.log("크기:", describeSize({ size: 1024 }));

// 런타임 값과 타입을 같은 이름으로 가져오면 번들러에 따라 부작용이 생길 수 있습니다.
// verbatimModuleSyntax 를 켜면 값 import 와 타입 import 를 명확히 구분해야 합니다.
type Order = { id: string; amount: number };
const order: Order = { id: "A-1001", amount: 36000 };
console.log("주문:", order);

// ESM 환경에서는 확장자와 패키지 exports 가 중요합니다.
// moduleResolution "bundler" 는 번들러가 해석하는 방식을 따르고,
// "node16"/"nodenext" 는 Node 의 ESM 규칙(확장자·exports)을 따릅니다.
const moduleStyle = {
  module: "preserve",
  moduleResolution: "bundler",
  verbatimModuleSyntax: true,
  noEmit: true,
} as const;
console.log("모듈 설정 예:", moduleStyle);

// 동적 import 는 런타임에 모듈을 불러옵니다. 타입은 정적으로 확인됩니다.
const loaded = await import("node:path");
console.log("동적 import:", loaded.sep);
