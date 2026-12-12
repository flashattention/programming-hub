// 타입 없는 라이브러리를 감싸는 어댑터
/// <reference path="../legacy-csv.d.ts" />
import type { CsvRow, ParseResult } from "legacy-csv";

type LegacyCsvModule = typeof import("legacy-csv");

// 패키지가 실제로는 JS 만 제공한다고 가정하고, 같은 모양의 런타임 구현을 둡니다.
const legacyCsv: LegacyCsvModule = {
  parseCsv(text, options = {}) {
    const delimiter = options.delimiter ?? ",";
    const [headerLine = "", ...lines] = text.trim().split("\n");
    const header = headerLine.split(delimiter);
    const rows: CsvRow[] = lines.filter(Boolean).map((line) => {
      const cells = line.split(delimiter);
      return Object.fromEntries(header.map((key, index) => [key, cells[index] ?? ""]));
    });
    return { rows, errors: [] };
  },
  stringifyCsv(rows, columns) {
    const keys = columns ?? Object.keys(rows[0] ?? {});
    return [keys.join(","), ...rows.map((row) => keys.map((key) => row[key] ?? "").join(","))].join("\n");
  },
};

// 도메인 타입으로 변환하는 어댑터. 외부 라이브러리의 문자열 기반 API 를
// 우리 코드의 숫자 타입으로 바꾸는 책임을 한 곳에 모읍니다.
type StockRow = { sku: string; quantity: number };

function toStockRows(result: ParseResult): StockRow[] {
  return result.rows.map((row) => ({
    sku: row.sku ?? "",
    quantity: Number(row.quantity ?? "0"),
  }));
}

const parsed = legacyCsv.parseCsv("sku,quantity\nKB-01,2\nMS-01,1");
const stock = toStockRows(parsed);
console.log("재고:", stock);
console.log("총 수량:", stock.reduce((sum, row) => sum + row.quantity, 0));

const serialized = legacyCsv.stringifyCsv(
  stock.map((row) => ({ sku: row.sku, quantity: String(row.quantity) })),
  ["sku", "quantity"],
);
console.log("직렬화:", serialized);

// 외부 타입을 그대로 도메인에 노출하지 않고, 경계에서 변환합니다.
// 이렇게 하면 라이브러리를 교체할 때 어댑터만 바꾸면 됩니다.
