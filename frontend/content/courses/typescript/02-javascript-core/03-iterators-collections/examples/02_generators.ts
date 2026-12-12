// 제너레이터: 멈췄다 이어 가며 값을 하나씩 내주는 함수
export {};

// --- 1) yield 에서 멈추고, next() 에서 이어 갑니다 ---
function* steps(): Generator<string> {
  console.log("  (본문 시작)");
  yield "결제 확인";
  console.log("  (첫 yield 다음부터 재개)");
  yield "포장";
  console.log("  (두 번째 yield 다음부터 재개)");
  yield "출고";
}

console.log("--- 실행 순서 ---");
const flow = steps();
console.log("제너레이터를 만들었지만 본문은 아직 실행 전입니다.");
console.log("next() →", flow.next());
console.log("next() →", flow.next());
console.log("next() →", flow.next());
console.log("next() →", flow.next());

// --- 2) 무한 시퀀스와 take ---
function* orderNumbers(prefix: string, start: number): Generator<string> {
  let next = start;
  while (true) {
    yield `${prefix}-${String(next).padStart(4, "0")}`;
    next += 1;
  }
}

function* take(source: Iterable<string>, limit: number): Generator<string> {
  if (limit <= 0) return;
  let count = 0;
  for (const value of source) {
    yield value;
    count += 1;
    if (count >= limit) return; // 제너레이터를 끝냅니다
  }
}

console.log("\n--- 무한 시퀀스에서 필요한 만큼만 ---");
console.log([...take(orderNumbers("ORD", 998), 4)]);

// --- 3) 지연 파이프라인: 로그에서 큰 결제 실패 2건 찾기 ---
type LogEntry = { orderId: string; status: string; amount: number };

const rawLog = [
  "A-1001,paid,36000",
  "A-1002,failed,8500",
  "A-1003,failed,129000",
  "A-1004,paid,54000",
  "A-1005,failed,310000",
  "A-1006,failed,990000",
  "A-1007,paid,12000",
  "A-1008,failed,450000",
];

let parsedCount = 0;

function* parseLines(lines: Iterable<string>): Generator<LogEntry> {
  for (const line of lines) {
    const [orderId = "", status = "", amount = "0"] = line.split(",");
    parsedCount += 1; // 실제로 파싱한 횟수를 셉니다
    yield { orderId, status, amount: Number(amount) };
  }
}

function* largeFailures(entries: Iterable<LogEntry>, minAmount: number): Generator<LogEntry> {
  for (const entry of entries) {
    if (entry.status === "failed" && entry.amount >= minAmount) {
      yield entry;
    }
  }
}

function firstN(entries: Iterable<LogEntry>, limit: number): LogEntry[] {
  const found: LogEntry[] = [];
  for (const entry of entries) {
    found.push(entry);
    if (found.length >= limit) break; // 여기서 멈추면 앞 단계들도 더 일하지 않습니다
  }
  return found;
}

console.log("\n--- 지연 파이프라인 ---");
const lazyResult = firstN(largeFailures(parseLines(rawLog), 100000), 2);
console.log("찾은 주문:", lazyResult.map((entry) => entry.orderId));
console.log(`전체 ${rawLog.length}줄 중 실제로 파싱한 줄: ${parsedCount}`);

// 같은 일을 배열 메서드로 하면 전부 파싱합니다.
parsedCount = 0;
const eagerResult = rawLog
  .map((line) => {
    const [orderId = "", status = "", amount = "0"] = line.split(",");
    parsedCount += 1;
    return { orderId, status, amount: Number(amount) };
  })
  .filter((entry) => entry.status === "failed" && entry.amount >= 100000)
  .slice(0, 2);
console.log("배열 메서드 결과:", eagerResult.map((entry) => entry.orderId), `/ 파싱한 줄: ${parsedCount}`);

// --- 4) yield* 로 다른 이터러블을 이어 붙이기 ---
function* allOrderIds(...sources: Iterable<string>[]): Generator<string> {
  for (const source of sources) {
    yield* source; // source 의 값을 하나씩 그대로 내줍니다
  }
}
console.log("\n--- yield* ---");
console.log([...allOrderIds(["A-1", "A-2"], new Set(["B-1"]), take(orderNumbers("C", 1), 2))]);

// --- 5) 이터레이터 헬퍼: 같은 파이프라인을 메서드 체인으로 ---
function* naturals(): Generator<number> {
  let n = 1;
  while (true) yield n++;
}
console.log("\n--- 이터레이터 헬퍼 ---");
const squares = naturals()
  .filter((n) => n % 3 === 0)
  .map((n) => n * n)
  .take(4)
  .toArray(); // 여기서 비로소 값을 끌어당깁니다
console.log("3의 배수의 제곱 4개:", squares);

parsedCount = 0;
const viaHelpers = parseLines(rawLog)
  .filter((entry) => entry.status === "failed" && entry.amount >= 100000)
  .map((entry) => entry.orderId)
  .take(2)
  .toArray();
console.log("헬퍼로 찾은 주문:", viaHelpers, `/ 파싱한 줄: ${parsedCount}`);

// 배열에서 시작하려면 values() 로 이터레이터를 얻습니다.
console.log("배열.values() 에서 시작:", rawLog.values().drop(6).map((line) => line.split(",")[0]).toArray());
