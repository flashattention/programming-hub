// 정답: rusqlite 로 재고 이동을 트랜잭션으로 구현하세요.
//
// 창고 재고 테이블은 다음과 같습니다.
//
//   inventory(sku TEXT PRIMARY KEY, qty INTEGER NOT NULL CHECK (qty >= 0))
//
// 아래 함수를 완성하면 자가 채점이 통과합니다. 스키마와 채점 구역은 바꾸지 마세요.
//
// 1. upsert_stock
//    - sku 가 없으면 qty 와 함께 새 행을 넣습니다.
//    - 이미 있으면 qty 를 주어진 값으로 덮어씁니다(더하기가 아닙니다).
// 2. stock_of
//    - sku 의 수량을 Some 으로, 없으면 None 을 돌려줍니다.
//    - rusqlite::OptionalExtension 의 `.optional()` 을 사용하세요.
// 3. transfer
//    - from 에서 qty 만큼 빼고 to 에 qty 만큼 더합니다. 하나의 트랜잭션입니다.
//    - qty 가 0 이하이거나, from/to 가 없거나, from 의 재고가 부족하면
//      아무것도 바꾸지 않고 Ok(false) 를 돌려줍니다.
//    - 성공하면 커밋하고 Ok(true) 를 돌려줍니다.
//    - 중간에 SQL 오류가 나면 tx 가 drop 되면서 롤백되어야 합니다.

use rusqlite::{Connection, OptionalExtension, Result, params};

fn setup(conn: &Connection) -> Result<()> {
    conn.execute_batch(
        "
        CREATE TABLE inventory (
            sku TEXT PRIMARY KEY,
            qty INTEGER NOT NULL CHECK (qty >= 0)
        );
        ",
    )
}

fn upsert_stock(conn: &Connection, sku: &str, qty: i64) -> Result<()> {
    conn.execute(
        "INSERT INTO inventory (sku, qty) VALUES (?1, ?2)
         ON CONFLICT(sku) DO UPDATE SET qty = excluded.qty",
        params![sku, qty],
    )?;
    Ok(())
}

fn stock_of(conn: &Connection, sku: &str) -> Result<Option<i64>> {
    conn.query_row("SELECT qty FROM inventory WHERE sku = ?1", params![sku], |row| row.get(0))
        .optional()
}

fn transfer(conn: &mut Connection, from: &str, to: &str, qty: i64) -> Result<bool> {
    if qty <= 0 {
        return Ok(false);
    }

    let tx = conn.transaction()?;

    let from_qty: Option<i64> = tx
        .query_row("SELECT qty FROM inventory WHERE sku = ?1", params![from], |row| row.get(0))
        .optional()?;
    let Some(from_qty) = from_qty else {
        return Ok(false); // tx drop → 롤백
    };

    let to_exists: Option<i64> = tx
        .query_row("SELECT qty FROM inventory WHERE sku = ?1", params![to], |row| row.get(0))
        .optional()?;
    if to_exists.is_none() || from_qty < qty {
        return Ok(false);
    }

    tx.execute("UPDATE inventory SET qty = qty - ?1 WHERE sku = ?2", params![qty, from])?;
    tx.execute("UPDATE inventory SET qty = qty + ?1 WHERE sku = ?2", params![qty, to])?;
    tx.commit()?;
    Ok(true)
}

fn main() -> Result<()> {
    // ---- 자가 채점
    let mut conn = Connection::open_in_memory()?;
    setup(&conn)?;

    upsert_stock(&conn, "KB-01", 10)?;
    upsert_stock(&conn, "MS-02", 5)?;
    assert_eq!(stock_of(&conn, "KB-01")?, Some(10), "upsert: 새 행");
    assert_eq!(stock_of(&conn, "MS-02")?, Some(5), "upsert: 새 행 2");
    assert_eq!(stock_of(&conn, "NONE")?, None, "stock_of: 없는 sku 는 None");

    upsert_stock(&conn, "KB-01", 12)?;
    assert_eq!(stock_of(&conn, "KB-01")?, Some(12), "upsert: 기존 행은 덮어쓰기");

    assert!(transfer(&mut conn, "KB-01", "MS-02", 3)?, "충분한 재고는 성공");
    assert_eq!(stock_of(&conn, "KB-01")?, Some(9), "보낸 쪽 감소");
    assert_eq!(stock_of(&conn, "MS-02")?, Some(8), "받은 쪽 증가");

    assert!(!transfer(&mut conn, "KB-01", "MS-02", 100)?, "재고 부족은 false");
    assert_eq!(stock_of(&conn, "KB-01")?, Some(9), "실패 시 보낸 쪽 그대로");
    assert_eq!(stock_of(&conn, "MS-02")?, Some(8), "실패 시 받은 쪽 그대로");

    assert!(!transfer(&mut conn, "NONE", "MS-02", 1)?, "없는 출발지는 false");
    assert!(!transfer(&mut conn, "KB-01", "NONE", 1)?, "없는 도착지는 false");
    assert!(!transfer(&mut conn, "KB-01", "MS-02", 0)?, "0 이동은 false");
    assert!(!transfer(&mut conn, "KB-01", "MS-02", -2)?, "음수 이동은 false");
    assert_eq!(stock_of(&conn, "KB-01")?, Some(9), "거부된 이동은 값 유지");

    let total: i64 = conn.query_row("SELECT SUM(qty) FROM inventory", [], |row| row.get(0))?;
    assert_eq!(total, 17, "이동은 전체 합계를 바꾸지 않습니다");

    // CHECK 제약은 음수 재고를 막습니다.
    let bad = conn.execute("UPDATE inventory SET qty = -1 WHERE sku = 'KB-01'", []);
    assert!(bad.is_err(), "음수 재고는 CHECK 위반");

    // 마지막 상태에서 한 번 더 왕복 이동해 합계가 유지되는지 확인합니다.
    assert!(transfer(&mut conn, "MS-02", "KB-01", 8)?);
    assert_eq!(stock_of(&conn, "KB-01")?, Some(17), "이동 후 KB-01");
    assert_eq!(stock_of(&conn, "MS-02")?, Some(0), "이동 후 MS-02");

    println!("✅ 모든 테스트 통과!");
    Ok(())
}
