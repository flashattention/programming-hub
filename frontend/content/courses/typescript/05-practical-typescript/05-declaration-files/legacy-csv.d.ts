// 타입이 없는 외부 모듈을 위한 앰비언트 선언
declare module "legacy-csv" {
  export type CsvValue = string;
  export type CsvRow = Record<string, CsvValue>;

  export type ParseResult = {
    rows: CsvRow[];
    errors: string[];
  };

  export function parseCsv(text: string, options?: { delimiter?: string }): ParseResult;
  export function stringifyCsv(rows: CsvRow[], columns?: string[]): string;
}
