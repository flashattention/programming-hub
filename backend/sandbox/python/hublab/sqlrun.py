""".sql 파일 실행기: `python -m hublab.sqlrun <file.sql>`

- 같은 폴더(없으면 작업 디렉터리 루트)의 setup.sql 을 먼저 적용한다 (출력하지 않는다).
- 파일의 문장을 순서대로 실행하고, 결과가 있는 문장은 표로 출력한다.
- 결과는 .hub/sql_results.json 에도 저장한다 → check.py 에서 `hublab.check.sql_results()` 로 읽는다.
- 엔진: 기본 SQLite(메모리). 파일 앞에 `-- hub: duckdb` 를 쓰면 DuckDB(Postgres 에 가까운 방언)를 쓴다.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

MAX_ROWS = 50


def split_statements(sql: str) -> list[str]:
    out, buf, quote, i = [], [], None, 0
    while i < len(sql):
        ch = sql[i]
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
            buf.append(ch)
        elif sql.startswith("--", i):
            j = sql.find("\n", i)
            j = len(sql) if j < 0 else j
            i = j
            continue
        elif sql.startswith("/*", i):
            j = sql.find("*/", i)
            i = len(sql) if j < 0 else j + 2
            continue
        elif ch == ";":
            stmt = "".join(buf).strip()
            if stmt:
                out.append(stmt)
            buf = []
        else:
            buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        out.append(tail)
    return out


def _width(s: str) -> int:
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def _pad(s: str, w: int) -> str:
    return s + " " * (w - _width(s))


def render(columns: list[str], rows: list[tuple]) -> str:
    cells = [["NULL" if v is None else str(v) for v in r] for r in rows[:MAX_ROWS]]
    widths = [max([_width(c)] + [_width(r[i]) for r in cells]) for i, c in enumerate(columns)]
    lines = [" | ".join(_pad(c, w) for c, w in zip(columns, widths)), "-+-".join("-" * w for w in widths)]
    lines += [" | ".join(_pad(v, w) for v, w in zip(r, widths)) for r in cells]
    more = f"\n… 외 {len(rows) - MAX_ROWS}행" if len(rows) > MAX_ROWS else ""
    return "\n".join(lines) + more + f"\n({len(rows)}행)"


def main() -> int:
    path = Path(sys.argv[1])
    sql = path.read_text(encoding="utf-8")
    use_duck = bool(re.search(r"^\s*--\s*hub:.*\bduckdb\b", sql[:400], re.M))
    setup = next((p for p in (path.parent / "setup.sql", Path("setup.sql")) if p.exists() and p.resolve() != path.resolve()), None)
    if setup and not use_duck:
        use_duck = bool(re.search(r"^\s*--\s*hub:.*\bduckdb\b", setup.read_text(encoding="utf-8")[:400], re.M))

    if use_duck:
        import duckdb

        con = duckdb.connect(":memory:")
    else:
        import sqlite3

        con = sqlite3.connect(":memory:")
        # 강의에서 명시적 BEGIN/COMMIT/ROLLBACK 을 쓸 수 있도록 자동 커밋 모드로 둔다.
        # (기본 격리 모드에서는 setup.sql 의 INSERT 가 연 트랜잭션 위에서 BEGIN 이 실패한다.)
        con.isolation_level = None
        con.execute("PRAGMA foreign_keys = ON")

    def execute(stmt: str):
        cur = con.execute(stmt)
        if cur is not None and cur.description:
            return [d[0] for d in cur.description], [tuple(r) for r in cur.fetchall()]
        return None

    if setup:
        for stmt in split_statements(setup.read_text(encoding="utf-8")):
            execute(stmt)

    results = []
    code = 0
    for n, stmt in enumerate(split_statements(sql), 1):
        head = " ".join(stmt.split())
        print(f"[{n}] {head[:100]}{'…' if len(head) > 100 else ''}")
        try:
            res = execute(stmt)
        except Exception as e:  # noqa: BLE001 - 엔진별 예외를 그대로 보여 준다
            print(f"오류: {type(e).__name__}: {e}", file=sys.stderr)
            code = 1
            break
        if res:
            cols, rows = res
            print(render(cols, rows))
            results.append({"sql": stmt, "columns": cols, "rows": [list(r) for r in rows]})
        else:
            print("OK")
        print()
    Path(".hub").mkdir(exist_ok=True)
    Path(".hub/sql_results.json").write_text(json.dumps(results, ensure_ascii=False, default=str), encoding="utf-8")
    return code


if __name__ == "__main__":
    sys.exit(main())
