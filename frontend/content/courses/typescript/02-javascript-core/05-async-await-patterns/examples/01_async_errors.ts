// 예제 1: async/await 에러 처리와 Promise 조합

async function loadOrder(id: string): Promise<{ id: string }> {
  if (!id) throw new Error("id가 없습니다");
  return { id };
}

try {
  const order = await loadOrder("HB-1");
  console.log("order:", order.id);
} catch (error) {
  console.error("실패:", error instanceof Error ? error.message : error);
}

const settled = await Promise.allSettled([
  loadOrder("HB-1"),
  Promise.reject(new Error("boom")),
  loadOrder(""),
]);
console.log("settled:", settled.map((r) => r.status));

const any = await Promise.any([
  Promise.reject(new Error("x")),
  loadOrder("HB-2"),
]);
console.log("any:", any.id);

const results = await Promise.all([loadOrder("HB-3"), loadOrder("HB-4")]);
console.log("all:", results.map((r) => r.id));

export {};
