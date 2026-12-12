-- 한빛물류 실습 데이터 (04-transactions-postgres)
-- 주문·재고·결제를 하나의 트랜잭션으로 묶는 연습용 스키마입니다.

CREATE TABLE products (
  product_id  TEXT PRIMARY KEY,
  name        TEXT NOT NULL,
  price_cents INTEGER NOT NULL CHECK (price_cents >= 0)
);

CREATE TABLE inventory (
  warehouse_id TEXT NOT NULL,
  product_id   TEXT NOT NULL REFERENCES products (product_id),
  qty          INTEGER NOT NULL CHECK (qty >= 0),
  PRIMARY KEY (warehouse_id, product_id)
);

CREATE TABLE orders (
  order_id     TEXT PRIMARY KEY,
  customer_id  INTEGER NOT NULL,
  status       TEXT NOT NULL CHECK (status IN ('PENDING', 'PAID', 'SHIPPED', 'CANCELLED')),
  total_cents  INTEGER NOT NULL CHECK (total_cents >= 0),
  created_at   TEXT NOT NULL
);

CREATE TABLE order_items (
  order_id    TEXT NOT NULL REFERENCES orders (order_id),
  product_id  TEXT NOT NULL REFERENCES products (product_id),
  qty         INTEGER NOT NULL CHECK (qty > 0),
  price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
  PRIMARY KEY (order_id, product_id)
);

CREATE TABLE payments (
  payment_id      INTEGER PRIMARY KEY,
  order_id        TEXT NOT NULL REFERENCES orders (order_id),
  amount_cents    INTEGER NOT NULL CHECK (amount_cents > 0),
  status          TEXT NOT NULL CHECK (status IN ('PENDING', 'CAPTURED', 'REFUNDED')),
  idempotency_key TEXT NOT NULL UNIQUE,
  created_at      TEXT NOT NULL
);

INSERT INTO products (product_id, name, price_cents) VALUES
  ('P-100', '포장박스(소)', 8500),
  ('P-200', '냉동새우 1kg', 25000),
  ('P-300', '아이스팩', 5000);

INSERT INTO inventory (warehouse_id, product_id, qty) VALUES
  ('WH-ICN', 'P-100', 10),
  ('WH-ICN', 'P-200', 5),
  ('WH-ICN', 'P-300', 5),
  ('WH-BSN', 'P-100', 3),
  ('WH-BSN', 'P-200', 2);

INSERT INTO orders (order_id, customer_id, status, total_cents, created_at) VALUES
  ('HB-8001', 1, 'PAID', 42000, '2026-04-10T09:00:00+09:00'),
  ('HB-8002', 2, 'SHIPPED', 17000, '2026-04-11T10:00:00+09:00'),
  ('HB-8003', 3, 'CANCELLED', 8500, '2026-04-12T11:00:00+09:00'),
  ('HB-8004', 4, 'PENDING', 50000, '2026-04-13T12:00:00+09:00');

INSERT INTO order_items (order_id, product_id, qty, price_cents) VALUES
  ('HB-8001', 'P-100', 2, 8500),
  ('HB-8001', 'P-200', 1, 25000),
  ('HB-8002', 'P-100', 2, 8500),
  ('HB-8003', 'P-100', 1, 8500),
  ('HB-8004', 'P-200', 2, 25000);

INSERT INTO payments (payment_id, order_id, amount_cents, status, idempotency_key, created_at) VALUES
  (1, 'HB-8001', 42000, 'CAPTURED', 'pay-HB-8001', '2026-04-10T09:01:00+09:00'),
  (2, 'HB-8002', 17000, 'CAPTURED', 'pay-HB-8002', '2026-04-11T10:01:00+09:00'),
  (3, 'HB-8004', 50000, 'PENDING', 'pay-HB-8004', '2026-04-13T12:01:00+09:00');
