// 강의 본문의 ```mermaid 블록을 실제 mermaid 파서로 검사한다.
//   node scripts/check-mermaid.mjs [경로에 포함될 문자열...]
import fs from "node:fs";
import path from "node:path";
import { JSDOM } from "jsdom";

const dom = new JSDOM("<!doctype html><html><body></body></html>", { pretendToBeVisual: true });
globalThis.window = dom.window;
globalThis.document = dom.window.document;
for (const k of ["DOMParser", "Element", "HTMLElement", "SVGElement", "Node", "navigator"]) {
  if (!(k in globalThis)) Object.defineProperty(globalThis, k, { value: dom.window[k], configurable: true });
}
const mermaid = (await import("mermaid")).default;
mermaid.initialize({ startOnLoad: false, securityLevel: "strict" });

const ROOT = path.join(process.cwd(), "content", "courses");
const filters = process.argv.slice(2);
const files = [];
const walk = (d) => {
  for (const e of fs.readdirSync(d, { withFileTypes: true })) {
    const p = path.join(d, e.name);
    if (e.isDirectory()) walk(p);
    else if (e.name === "lesson.md") files.push(p);
  }
};
walk(ROOT);

let total = 0, bad = 0;
for (const f of files.sort()) {
  const rel = path.relative(ROOT, f);
  if (filters.length && !filters.some((x) => rel.includes(x))) continue;
  const src = fs.readFileSync(f, "utf8");
  for (const m of src.matchAll(/```mermaid\n([\s\S]*?)```/g)) {
    total++;
    const line = src.slice(0, m.index).split("\n").length;
    try {
      await mermaid.parse(m[1]);
    } catch (e) {
      bad++;
      console.log(`❌ ${rel}:${line} — ${String(e.message || e).split("\n").slice(0, 3).join(" ")}`);
    }
  }
}
console.log(`\n${total} mermaid 블록, ${bad} 오류`);
process.exit(bad ? 1 : 0);
