// rusqlite 로 메모리 데이터베이스를 만들고 테이블·삽입·조회를 실행합니다.
//
// SQLite 는 파일 없이 `:memory:` 로 시작할 수 있어 테스트에 편리합니다.
// 실제 서비스에서는 파일이나 WAL 모드를 쓰지만 SQL 문법과 API 는 같습니다.

use rusqlite::{Connection, Result, params};

fn main() -> Result<()> {
    let conn = Connection::open_in_memory()?;

    conn.execute_batch(
        "
        PRAGMA foreign_keys = ON;

        CREATE TABLE customers (
            id      INTEGER PRIMARY KEY,
            name    TEXT NOT NULL,
            email   TEXT NOT NULL UNIQUE
        );

        CREATE TABLE orders (
            id          INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL REFERENCES customers(id),
            total_cents INTEGER NOT NULL CHECK (total_cents >= 0),
            status      TEXT NOT NULL DEFAULT 'pending'
        );
        ",
    )?;

    // 값을 직접 문자열로 붙이지 않고 params! 로 바인딩합니다.
    conn.execute(
        "INSERT INTO customers (id, name, email) VALUES (?1, ?2, ?3)",
        params![1, "김서연", "seoyeon@example.com"],
    )?;
    conn.execute(
        "INSERT INTO customers (id, name, email) VALUES (?1, ?2, ?3)",
        params![2, "박민준", "minjun@example.com"],
    )?;

    let inserted = conn.execute(
        "INSERT INTO orders (id, customer_id, total_cents, status) VALUES (?1, ?2, ?3, ?4)",
        params![100, 1, 93_000, "paid"],
    )?;
    assert_eq!(inserted, 1, "한 행이 삽입되어야 합니다");

    // 단일 값 조회
    let name: String = conn.query_row(
        "SELECT name FROM customers WHERE id = ?1",
        params![1],
        |row| row.get(0),
    )?;
    assert_eq!(name, "김서연");

    // 여러 행 조회
    let mut stmt = conn.prepare(
        "SELECT o.id, c.name, o.total_cents
         FROM orders o
         JOIN customers c ON c.id = o.customer_id
         ORDER BY o.id",
    )?;
    let rows = stmt.query_map([], |row| {
        Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?, row.get::<_, i64>(2)?))
    })?;

    let mut found = Vec::new();
    for row in rows {
        found.push(row?);
    }
    assert_eq!(found, vec![(100, String::from("김서연"), 93_000)]);
    assert_eq!(found[0].2, 93_000);

    // CHECK 제약은 잘못된 값을 거부합니다.
    let bad = conn.execute(
        "INSERT INTO orders (id, customer_id, total_cents) VALUES (?1, ?2, ?3)",
        params![101, 1, -1],
    );
    assert!(bad.is_err(), "음수 금액은 CHECK 로 거부되어야 합니다");

    println!("✅ 메모리 DB 생성·삽입·조회 완료");
    Ok(())
}
