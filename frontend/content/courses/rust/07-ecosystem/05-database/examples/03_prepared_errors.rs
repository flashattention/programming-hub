// 준비된 문장 재사용, UPSERT, OptionalExtension, 오류 매핑을 확인합니다.
//
// 반복문 안에서 SQL 문자열을 매번 prepare 하면 파싱 비용이 듭니다.
// Statement 를 한 번 만들고 값만 바꿔 실행하는 것이 기본입니다.

use rusqlite::{Connection, Error, OptionalExtension, Result, params};

fn setup(conn: &Connection) -> Result<()> {
    conn.execute_batch(
        "
        CREATE TABLE products (
            sku   TEXT PRIMARY KEY,
            name  TEXT NOT NULL,
            price INTEGER NOT NULL CHECK (price > 0),
            stock INTEGER NOT NULL DEFAULT 0
        );
        ",
    )
}

fn upsert(conn: &Connection, sku: &str, name: &str, price: i64) -> Result<()> {
    conn.execute(
        "INSERT INTO products (sku, name, price) VALUES (?1, ?2, ?3)
         ON CONFLICT(sku) DO UPDATE SET name = excluded.name, price = excluded.price",
        params![sku, name, price],
    )?;
    Ok(())
}

fn find_name(conn: &Connection, sku: &str) -> Result<Option<String>> {
    conn.query_row("SELECT name FROM products WHERE sku = ?1", params![sku], |row| row.get(0))
        .optional()
}

fn main() -> Result<()> {
    let conn = Connection::open_in_memory()?;
    setup(&conn)?;

    upsert(&conn, "KB-01", "기계식 키보드", 39_000)?;
    upsert(&conn, "KB-01", "기계식 키보드 (적축)", 42_000)?; // 같은 키 → 갱신

    let name = find_name(&conn, "KB-01")?.expect("존재하는 상품");
    assert_eq!(name, "기계식 키보드 (적축)");
    assert!(find_name(&conn, "NONE")?.is_none(), "없는 상품은 None");

    // 준비된 문장을 재사용해 여러 행을 빠르게 넣습니다.
    let mut stmt = conn.prepare("INSERT INTO products (sku, name, price, stock) VALUES (?1, ?2, ?3, ?4)")?;
    for (sku, label, price, stock) in [
        ("MS-02", "무선 마우스", 15_000, 20),
        ("CB-03", "USB-C 케이블", 8_000, 50),
        ("HD-04", "헤드셋", 52_000, 5),
    ] {
        stmt.execute(params![sku, label, price, stock])?;
    }
    drop(stmt);

    let count: i64 = conn.query_row("SELECT COUNT(*) FROM products", [], |row| row.get(0))?;
    assert_eq!(count, 4);

    // 조건에 맞는 행만 조회하고, 없으면 QueryReturnedNoRows 를 매핑합니다.
    let cheap = conn.query_row(
        "SELECT sku FROM products WHERE price < ?1 ORDER BY price LIMIT 1",
        params![10_000],
        |row| row.get::<_, String>(0),
    );
    assert_eq!(cheap?, "CB-03");

    let missing = conn.query_row("SELECT sku FROM products WHERE sku = ?1", ["NONE"], |row| {
        row.get::<_, String>(0)
    });
    match missing {
        Err(Error::QueryReturnedNoRows) => {}
        other => panic!("없는 행은 QueryReturnedNoRows 여야 합니다: {other:?}"),
    }

    // CHECK 제약 위반은 SqliteFailure 로 옵니다.
    let bad = conn.execute(
        "INSERT INTO products (sku, name, price) VALUES ('BAD', '나쁜 상품', 0)",
        [],
    );
    match bad {
        Err(Error::SqliteFailure(err, _)) => {
            assert_eq!(err.code, rusqlite::ErrorCode::ConstraintViolation);
        }
        other => panic!("CHECK 위반이어야 합니다: {other:?}"),
    }

    println!("✅ 준비된 문장·UPSERT·오류 매핑 확인 완료");
    Ok(())
}
