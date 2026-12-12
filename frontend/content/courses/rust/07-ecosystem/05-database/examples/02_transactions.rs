// 트랜잭션으로 여러 SQL 을 하나의 단위로 묶습니다.
//
// `conn.transaction()` 은 &mut Connection 을 빌려 BEGIN 을 실행합니다.
// tx.commit() 을 부르면 COMMIT, tx 가 그냥 drop 되면 ROLLBACK 입니다.

use rusqlite::{Connection, Result, params};

fn setup(conn: &Connection) -> Result<()> {
    conn.execute_batch(
        "
        CREATE TABLE inventory (
            sku TEXT PRIMARY KEY,
            qty INTEGER NOT NULL CHECK (qty >= 0)
        );
        INSERT INTO inventory (sku, qty) VALUES ('KB-01', 10), ('MS-02', 5);
        ",
    )
}

fn qty(conn: &Connection, sku: &str) -> Result<i64> {
    conn.query_row("SELECT qty FROM inventory WHERE sku = ?1", params![sku], |row| row.get(0))
}

fn main() -> Result<()> {
    let mut conn = Connection::open_in_memory()?;
    setup(&conn)?;

    // 성공하는 트랜잭션: 두 재고를 함께 갱신합니다.
    {
        let tx = conn.transaction()?;
        tx.execute("UPDATE inventory SET qty = qty - ?1 WHERE sku = ?2", params![3, "KB-01"])?;
        tx.execute("UPDATE inventory SET qty = qty + ?1 WHERE sku = ?2", params![3, "MS-02"])?;
        tx.commit()?;
    }
    assert_eq!(qty(&conn, "KB-01")?, 7);
    assert_eq!(qty(&conn, "MS-02")?, 8);

    // 실패하는 트랜잭션: CHECK 위반이 나면 커밋하지 않고 롤백합니다.
    let result = (|| -> Result<()> {
        let tx = conn.transaction()?;
        tx.execute("UPDATE inventory SET qty = qty - ?1 WHERE sku = ?2", params![100, "KB-01"])?;
        tx.execute("UPDATE inventory SET qty = qty + ?1 WHERE sku = ?2", params![100, "MS-02"])?;
        tx.commit()?;
        Ok(())
    })();

    assert!(result.is_err(), "재고보다 많이 빼면 CHECK 위반");
    assert_eq!(qty(&conn, "KB-01")?, 7, "실패한 트랜잭션은 첫 UPDATE 도 되돌립니다");
    assert_eq!(qty(&conn, "MS-02")?, 8, "두 번째 UPDATE 도 적용되지 않습니다");

    // 명시적으로 롤백할 수도 있습니다.
    {
        let tx = conn.transaction()?;
        tx.execute("UPDATE inventory SET qty = 0 WHERE sku = 'KB-01'", [])?;
        tx.rollback()?;
    }
    assert_eq!(qty(&conn, "KB-01")?, 7, "rollback 후 원래 값");

    println!("✅ 트랜잭션 커밋·롤백 확인 완료");
    Ok(())
}
