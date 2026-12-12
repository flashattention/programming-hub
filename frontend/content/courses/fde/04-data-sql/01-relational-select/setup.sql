-- 한빛물류 실습 데이터 (01-relational-select): 창고·화주·기사·주문
-- 이 파일은 exercise.sql / examples/*.sql 을 실행하기 전에 자동으로 먼저 실행됩니다.

CREATE TABLE warehouses (
  warehouse_id TEXT PRIMARY KEY,       -- 창고 코드 (WH-ICN)
  name         TEXT NOT NULL,
  region       TEXT NOT NULL,
  opened_on    TEXT NOT NULL           -- 개소일 YYYY-MM-DD
);

CREATE TABLE shippers (
  shipper_id     INTEGER PRIMARY KEY,  -- 화주 번호
  name           TEXT NOT NULL UNIQUE, -- 상호
  tier           TEXT NOT NULL,        -- 계약 등급 BASIC / PREMIUM
  region         TEXT,                 -- 본사 지역 (모르면 NULL)
  contract_start TEXT NOT NULL         -- 계약 시작일 YYYY-MM-DD
);

CREATE TABLE drivers (
  driver_id    TEXT PRIMARY KEY,       -- 기사 ID (D07)
  warehouse_id TEXT NOT NULL REFERENCES warehouses (warehouse_id),
  region       TEXT NOT NULL,          -- 담당 지역
  vehicle      TEXT NOT NULL,          -- 차량 (1톤 / 2.5톤)
  phone        TEXT                    -- 연락처 (미등록이면 NULL)
);

CREATE TABLE orders (
  order_id      TEXT PRIMARY KEY,      -- 주문 ID (HB-5001)
  shipper_id    INTEGER NOT NULL REFERENCES shippers (shipper_id),
  order_date    TEXT NOT NULL,         -- 주문일 YYYY-MM-DD
  region        TEXT NOT NULL,         -- 배송지 지역
  amount        INTEGER NOT NULL,      -- 주문 금액(원) = 품목 합계
  status        TEXT NOT NULL,         -- CONFIRMED / CANCELLED
  promised_date TEXT,                  -- 약속 납기일 (약속 없으면 NULL)
  memo          TEXT                   -- 배송 메모 (없으면 NULL)
);

INSERT INTO warehouses (warehouse_id, name, region, opened_on) VALUES
  ('WH-ICN', '인천센터', '인천', '2012-03-01'),
  ('WH-BSN', '부산센터', '부산', '2015-07-01'),
  ('WH-GGI', '경기센터', '경기', '2019-11-01');

INSERT INTO shippers (shipper_id, name, tier, region, contract_start) VALUES
  (1, '대성상사', 'PREMIUM', '부산', '2021-02-01'),
  (2, '바다수산', 'BASIC', '부산', '2022-05-15'),
  (3, '한결가구', 'PREMIUM', '경기', '2020-09-01'),
  (4, '오름전자', 'PREMIUM', '서울', '2023-01-10'),
  (5, '푸른식품', 'BASIC', '광주', '2024-03-01'),
  (6, '미래문구', 'BASIC', NULL, '2025-08-01'),
  (7, '새봄화장품', 'BASIC', '서울', '2026-04-01');

INSERT INTO drivers (driver_id, warehouse_id, region, vehicle, phone) VALUES
  ('D01', 'WH-ICN', '인천', '1톤', '010-2201-0001'),
  ('D03', 'WH-ICN', '서울', '1톤', '010-2201-0003'),
  ('D05', 'WH-GGI', '경기', '2.5톤', NULL),
  ('D07', 'WH-GGI', '서울', '1톤', '010-2201-0007'),
  ('D09', 'WH-BSN', '부산', '1톤', '010-2201-0009'),
  ('D11', 'WH-BSN', '부산', '2.5톤', '010-2201-0011'),
  ('D14', 'WH-BSN', '대구', '1톤', NULL),
  ('D16', 'WH-ICN', '인천', '1톤', '010-2201-0016');

INSERT INTO orders (order_id, shipper_id, order_date, region, amount, status, promised_date, memo) VALUES
  ('HB-5001', 3, '2026-04-13', '광주', 1050000, 'CONFIRMED', '2026-04-15', NULL),
  ('HB-5002', 1, '2026-04-13', '부산', 237000, 'CONFIRMED', '2026-04-15', NULL),
  ('HB-5003', 4, '2026-04-13', '경기', 124000, 'CONFIRMED', NULL, NULL),
  ('HB-5004', 1, '2026-04-13', '대구', 134000, 'CONFIRMED', '2026-04-15', NULL),
  ('HB-5005', 1, '2026-04-13', '부산', 17000, 'CONFIRMED', '2026-04-16', NULL),
  ('HB-5006', 2, '2026-04-13', '경기', 30000, 'CONFIRMED', NULL, NULL),
  ('HB-5007', 2, '2026-04-13', '서울', 18000, 'CANCELLED', '2026-04-14', NULL),
  ('HB-5008', 4, '2026-04-13', '인천', 535000, 'CONFIRMED', '2026-04-15', '파손주의'),
  ('HB-5009', 4, '2026-04-14', '부산', 398000, 'CONFIRMED', '2026-04-16', NULL),
  ('HB-5010', 2, '2026-04-14', '부산', 30000, 'CONFIRMED', '2026-04-16', NULL),
  ('HB-5011', 1, '2026-04-14', '제주', 14500, 'CONFIRMED', '2026-04-17', NULL),
  ('HB-5012', 1, '2026-04-14', '대구', 49500, 'CONFIRMED', '2026-04-16', ''),
  ('HB-5013', 5, '2026-04-14', '부산', 274000, 'CONFIRMED', '2026-04-17', NULL),
  ('HB-5014', 4, '2026-04-14', '경기', 180000, 'CONFIRMED', NULL, '파손주의'),
  ('HB-5015', 1, '2026-04-14', '부산', 34000, 'CONFIRMED', '2026-04-15', '파손주의'),
  ('HB-5016', 1, '2026-04-14', '서울', 85000, 'CONFIRMED', '2026-04-16', NULL),
  ('HB-5017', 2, '2026-04-15', '부산', 36000, 'CONFIRMED', '2026-04-17', NULL),
  ('HB-5018', 4, '2026-04-15', '부산', 124000, 'CONFIRMED', '2026-04-18', NULL),
  ('HB-5019', 4, '2026-04-15', '부산', 447000, 'CONFIRMED', '2026-04-17', '부재시 경비실'),
  ('HB-5020', 4, '2026-04-15', '서울', 70000, 'CANCELLED', '2026-04-16', NULL),
  ('HB-5021', 2, '2026-04-15', '부산', 36000, 'CONFIRMED', '2026-04-17', '파손주의'),
  ('HB-5022', 2, '2026-04-15', '제주', 108000, 'CONFIRMED', '2026-04-17', '파손주의'),
  ('HB-5023', 2, '2026-04-15', '서울', 72000, 'CONFIRMED', '2026-04-17', NULL),
  ('HB-5024', 2, '2026-04-15', '인천', 30000, 'CONFIRMED', '2026-04-18', NULL),
  ('HB-5025', 1, '2026-04-17', '부산', 31500, 'CONFIRMED', '2026-04-19', NULL),
  ('HB-5026', 1, '2026-04-17', '부산', 90000, 'CONFIRMED', '2026-04-19', NULL),
  ('HB-5027', 1, '2026-04-17', '부산', 85000, 'CONFIRMED', '2026-04-19', NULL),
  ('HB-5028', 3, '2026-04-17', '대구', 570000, 'CONFIRMED', '2026-04-19', NULL),
  ('HB-5029', 4, '2026-04-17', '대구', 283000, 'CONFIRMED', '2026-04-20', NULL),
  ('HB-5030', 2, '2026-04-17', '부산', 60000, 'CONFIRMED', '2026-04-19', '파손주의'),
  ('HB-5031', 2, '2026-04-17', '인천', 162000, 'CONFIRMED', '2026-04-19', NULL),
  ('HB-5032', 2, '2026-04-17', '부산', 30000, 'CONFIRMED', NULL, NULL),
  ('HB-5033', 5, '2026-04-18', '경기', 146000, 'CONFIRMED', '2026-04-21', NULL),
  ('HB-5034', 1, '2026-04-18', '제주', 75000, 'CANCELLED', NULL, NULL),
  ('HB-5035', 1, '2026-04-18', '부산', 47000, 'CONFIRMED', '2026-04-19', NULL),
  ('HB-5036', 3, '2026-04-18', '부산', 1350000, 'CONFIRMED', NULL, NULL),
  ('HB-5037', 1, '2026-04-18', '부산', 111000, 'CONFIRMED', '2026-04-21', NULL),
  ('HB-5038', 3, '2026-04-18', '인천', 360000, 'CONFIRMED', '2026-04-19', '부재시 경비실'),
  ('HB-5039', 4, '2026-04-18', '대구', 303000, 'CONFIRMED', '2026-04-19', '부재시 경비실'),
  ('HB-5040', 3, '2026-04-18', '서울', 2670000, 'CONFIRMED', NULL, '부재시 경비실');
