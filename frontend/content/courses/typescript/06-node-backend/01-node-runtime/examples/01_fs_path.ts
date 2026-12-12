// fs/promises 와 path 로 주문 로그 파일 다루기
// 실행하면 임시 디렉터리에 JSONL 로그를 쓰고, 원자적으로 교체한 뒤 다시 읽습니다.
import { mkdtemp, readFile, rename, rm, stat, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import * as path from "node:path";

const dir = await mkdtemp(path.join(tmpdir(), "hub-orders-"));
const logPath = path.join(dir, "orders.jsonl");

// 1. 여러 줄을 한 번에 쓰기. 마지막에 개행을 넣어 줄 단위 도구와 호환되게 합니다.
const rows = [
  { id: "A-1001", amount: 36000, status: "paid" },
  { id: "A-1002", amount: 12500, status: "paid" },
];
const body = rows.map((row) => JSON.stringify(row)).join("\n") + "\n";
await writeFile(logPath, body, "utf8");

// 2. 경로를 분해하면 확장자·이름·디렉터리를 따로 다룰 수 있습니다.
const parsed = path.parse(logPath);
console.log("디렉터리:", path.basename(parsed.dir));
console.log("파일 이름:", parsed.name, "확장자:", parsed.ext);

// 3. 읽을 때는 인코딩을 명시합니다. 지정하지 않으면 Buffer 가 됩니다.
const text = await readFile(logPath, "utf8");
const loaded = text
  .split("\n")
  .filter((line) => line.trim() !== "")
  .map((line) => JSON.parse(line) as { id: string; amount: number; status: string });
console.log("읽은 주문:", loaded.length, "합계:", loaded.reduce((sum, row) => sum + row.amount, 0));

// 4. 원자적 교체: 같은 디렉터리에 임시 파일을 쓰고 rename 합니다.
//    rename 은 같은 파일 시스템 안에서 원자적이므로, 읽는 쪽이 반쯤 쓰인 파일을 보지 않습니다.
const nextPath = path.join(dir, "orders.next.jsonl");
const swapped = [...loaded, { id: "A-1003", amount: 8000, status: "paid" }];
await writeFile(nextPath, swapped.map((row) => JSON.stringify(row)).join("\n") + "\n", "utf8");
await rename(nextPath, logPath);

const after = (await readFile(logPath, "utf8")).trim().split("\n");
console.log("교체 후 줄 수:", after.length);
const leftover = await stat(nextPath).then(() => true, () => false);
console.log("임시 파일 남음:", leftover);

// 5. 경로 결합은 문자열 더하기 대신 path.join 을 씁니다. OS 별 구분자를 처리합니다.
console.log("상대 경로:", path.relative(dir, logPath));
console.log("현재 모듈 디렉터리:", path.basename(import.meta.dirname));

// 6. 임시 디렉터리 정리. force:true 로 이미 없어도 오류가 나지 않게 합니다.
await rm(dir, { recursive: true, force: true });
console.log("정리 완료");
