// 콜 스택 · 태스크 큐 · 마이크로태스크 큐: 출력 순서로 확인하기
export {};

// --- 1) 동기 코드 → 마이크로태스크 → 태스크(타이머) ---
console.log("--- 1) 기본 순서 ---");
const order: string[] = [];

setTimeout(() => order.push("타이머(0ms)"), 0);                 // 태스크 큐
Promise.resolve().then(() => order.push("Promise.then"));       // 마이크로태스크 큐
queueMicrotask(() => order.push("queueMicrotask"));             // 마이크로태스크 큐
order.push("동기 코드");                                         // 지금 바로

console.log("동기 코드가 끝난 직후:", order);                    // 아직 콜백은 하나도 실행 전

await new Promise((resolve) => setTimeout(resolve, 20));         // 잠시 기다렸다가 결과를 봅니다
console.log("조금 뒤:", order.join(" → "));

// --- 2) 마이크로태스크는 "전부" 비운 뒤에야 다음 태스크로 ---
console.log("\n--- 2) 마이크로태스크 안에서 또 마이크로태스크 ---");
const order2: string[] = [];
setTimeout(() => order2.push("타이머"), 0);
Promise.resolve()
  .then(() => order2.push("then 1"))
  .then(() => order2.push("then 2 (then 1 이 끝나야 등록됨)"))
  .then(() => order2.push("then 3"));
await new Promise((resolve) => setTimeout(resolve, 20));
console.log(order2.join(" → "));
console.log("타이머가 0ms 였어도, 이어지는 then 3개가 모두 끝난 뒤에 실행됩니다.");

// --- 3) 콜 스택을 오래 붙잡으면 타이머도 늦어진다 ---
console.log("\n--- 3) 블로킹 코드와 타이머 지연 ---");
const scheduledAt = performance.now();
await new Promise<void>((resolve) => {
  setTimeout(() => {
    const late = performance.now() - scheduledAt;
    console.log(`10ms 타이머가 실제로는 약 ${Math.round(late / 10) * 10}ms 뒤에 실행되었습니다.`);
    resolve();
  }, 10);

  // 150ms 동안 콜 스택을 놓지 않는 동기 계산 (예: 큰 JSON 파싱, 무거운 반복문)
  const until = performance.now() + 150;
  let spins = 0;
  while (performance.now() < until) spins += 1;
  console.log("무거운 동기 계산 끝 — 이제야 이벤트 루프가 타이머를 확인할 수 있습니다.");
});

// --- 4) setTimeout 의 지연 시간은 "최소" 대기 시간 ---
console.log("\n--- 4) 같은 지연 시간이면 등록 순서대로 ---");
const order4: string[] = [];
setTimeout(() => order4.push("B(10ms)"), 10);
setTimeout(() => order4.push("A(0ms)"), 0);
setTimeout(() => order4.push("C(10ms)"), 10);
await new Promise((resolve) => setTimeout(resolve, 40));
console.log(order4.join(" → "));
