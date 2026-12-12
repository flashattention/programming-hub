// 앰비언트 전역 선언과 타입 전용 모듈 사용
/// <reference path="../legacy-csv.d.ts" />
import type { CsvRow, ParseResult } from "legacy-csv";

declare global {
  var __APP_VERSION__: string;
}

globalThis.__APP_VERSION__ = "7.0.0";
console.log("앱 버전:", globalThis.__APP_VERSION__);

// 외부 모듈의 타입만 가져오고, 런타임은 로컬 구현으로 대체합니다.
// 실제 프로젝트에서는 npm 패키지가 이 자리에 들어갑니다.
function parseCsv(text: string, options: { delimiter?: string } = {}): ParseResult {
  const delimiter = options.delimiter ?? ",";
  const lines = text.trim().split("\n");
  const header = lines[0]?.split(delimiter) ?? [];
  const rows: CsvRow[] = [];
  const errors: string[] = [];

  lines.slice(1).forEach((line, index) => {
    const cells = line.split(delimiter);
    if (cells.length !== header.length) {
      errors.push(`${index + 2}행: 열 수가 맞지 않습니다`);
      return;
    }
    const row: CsvRow = {};
    header.forEach((key, cellIndex) => {
      row[key] = cells[cellIndex] ?? "";
    });
    rows.push(row);
  });

  return { rows, errors };
}

function stringifyCsv(rows: CsvRow[], columns?: string[]): string {
  const keys = columns ?? Object.keys(rows[0] ?? {});
  const header = keys.join(",");
  const body = rows.map((row) => keys.map((key) => row[key] ?? "").join(","));
  return [header, ...body].join("\n");
}

const parsed = parseCsv("sku,quantity\nKB-01,2\nMS-01,1");
console.log("행:", parsed.rows);
console.log("오류:", parsed.errors);
console.log("다시 문자열로:", stringifyCsv(parsed.rows));

// 타입 별칭으로 외부 모듈 전체의 모양을 참조할 수 있습니다.
type LegacyCsvModule = typeof import("legacy-csv");
const legacy: LegacyCsvModule = { parseCsv, stringifyCsv };
console.log("모듈 타입 사용:", legacy.parseCsv("a,b\n1,2").rows);

