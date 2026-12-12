"""예제 3: SQLite 트리거와 워터마크로 변경 데이터 캡처(CDC) 흉내 내기"""

import sqlite3

con = sqlite3.connect(":memory:")
con.executescript(
    """
    CREATE TABLE orders (
      order_id TEXT PRIMARY KEY,
      status   TEXT NOT NULL,
      updated_at TEXT
    );

    CREATE TABLE order_changes (
      change_id INTEGER PRIMARY KEY AUTOINCREMENT,
      order_id  TEXT NOT NULL,
      op        TEXT NOT NULL,
      changed_at TEXT NOT NULL
    );

    CREATE TRIGGER orders_ai AFTER INSERT ON orders
    BEGIN
      INSERT INTO order_changes (order_id, op, changed_at)
      VALUES (NEW.order_id, 'INSERT', CURRENT_TIMESTAMP);
    END;

    CREATE TRIGGER orders_au AFTER UPDATE ON orders
    BEGIN
      INSERT INTO order_changes (order_id, op, changed_at)
      VALUES (NEW.order_id, 'UPDATE', CURRENT_TIMESTAMP);
    END;
    """
)

con.executemany(
    "INSERT INTO orders (order_id, status, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
    [("HB-7001", "PAID"), ("HB-7002", "SHIPPED"), ("HB-7003", "PAID")],
)
con.execute("UPDATE orders SET status = 'DELIVERED', updated_at = CURRENT_TIMESTAMP WHERE order_id = 'HB-7002'")
con.commit()

watermark = 0
changes = con.execute(
    "SELECT change_id, order_id, op FROM order_changes WHERE change_id > ? ORDER BY change_id",
    (watermark,),
).fetchall()
print("changes since", watermark, ":", changes)

if changes:
    watermark = changes[-1][0]
print("new watermark:", watermark)

again = con.execute(
    "SELECT change_id FROM order_changes WHERE change_id > ? ORDER BY change_id",
    (watermark,),
).fetchall()
print("next run:", again)
