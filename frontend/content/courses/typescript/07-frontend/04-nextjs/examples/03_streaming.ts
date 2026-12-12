// 스트리밍 SSR: shell 을 먼저 보내고 준비된 섹션을 이어 붙이기
import { setTimeout as delay } from "node:timers/promises";

const encoder = new TextEncoder();

type Section = { id: string; render: () => Promise<string> };

const sections: Section[] = [
  {
    id: "orders",
    render: async () => {
      await delay(30);
      return `<section id="orders"><h2>최근 주문</h2><p>A-1001 · 36,000원</p></section>`;
    },
  },
  {
    id: "recommendations",
    render: async () => {
      await delay(10);
      return `<section id="recommendations"><h2>추천 상품</h2><p>키보드</p></section>`;
    },
  },
];

// 1. ReadableStream 으로 HTML 조각을 순서대로 흘려보냅니다.
//    Next.js 의 Suspense 스트리밍도 같은 원리로, 준비된 경계부터 전송합니다.
function createHtmlStream(): ReadableStream<Uint8Array> {
  return new ReadableStream<Uint8Array>({
    async start(controller) {
      const shell = `<!doctype html><html><head><title>주문</title></head><body><h1>대시보드</h1><div id="fallback">불러오는 중…</div>`;
      controller.enqueue(encoder.encode(shell));

      for (const section of sections) {
        const html = await section.render();
        controller.enqueue(encoder.encode(html));
      }

      controller.enqueue(encoder.encode(`</body></html>`));
      controller.close();
    },
  });
}

const response = new Response(createHtmlStream(), {
  headers: { "content-type": "text/html; charset=utf-8", "transfer-encoding": "chunked" },
});

const reader = response.body?.getReader();
if (!reader) throw new Error("스트림 본문이 없습니다");

const chunks: string[] = [];
while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  chunks.push(new TextDecoder().decode(value));
}

console.log("청크 수:", chunks.length);
chunks.forEach((chunk, index) => {
  console.log(`#${index + 1}`, chunk.slice(0, 60).replaceAll("\n", " "), "…");
});

// 2. 첫 청크에는 fallback 이 있고, 이후 섹션이 도착합니다.
console.log("첫 청크에 fallback:", chunks[0]?.includes("불러오는 중"));
console.log("마지막 청크에 닫는 태그:", chunks.at(-1)?.includes("</html>"));
console.log("전체 길이:", chunks.join("").length);

// 3. 스트림이 실패하면 이미 보낸 부분은 되돌릴 수 없습니다.
//    그래서 스트리밍 응답은 "부분 실패" UI 를 함께 설계해야 합니다.
const failing = new ReadableStream<Uint8Array>({
  start(controller) {
    controller.enqueue(encoder.encode("<p>일부 데이터</p>"));
    controller.error(new Error("DB 연결 끊김"));
  },
});

try {
  const res = new Response(failing);
  await res.text();
} catch (error) {
  console.log("스트림 오류:", error instanceof Error ? error.message : error);
}
