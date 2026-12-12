-- 한빛물류 실습 데이터 (02-joins-aggregation): 창고·화주·기사·주문·주문 품목·배송 건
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

CREATE TABLE order_items (
  item_id    INTEGER PRIMARY KEY,
  order_id   TEXT NOT NULL REFERENCES orders (order_id),
  sku        TEXT NOT NULL,            -- 상품 코드
  item_name  TEXT NOT NULL,
  qty        INTEGER NOT NULL,
  unit_price INTEGER NOT NULL          -- 단가(원)
);

CREATE TABLE shipments (
  shipment_id  INTEGER PRIMARY KEY,    -- 배송 건 번호 (주문 하나에 여러 건일 수 있음)
  order_id     TEXT NOT NULL REFERENCES orders (order_id),
  warehouse_id TEXT NOT NULL REFERENCES warehouses (warehouse_id),
  driver_id    TEXT REFERENCES drivers (driver_id),  -- 배차 전이면 NULL
  status       TEXT NOT NULL,          -- 현재 배송 상태
  shipped_at   TEXT,                   -- 출고 시각 (ISO 8601, +09:00)
  delivered_at TEXT,                   -- 배송 완료 시각
  fail_reason  TEXT                    -- 실패·반품 사유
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

INSERT INTO order_items (item_id, order_id, sku, item_name, qty, unit_price) VALUES
  (1, 'HB-5001', 'HG-CHAIR', '원목 의자', 5, 120000),
  (2, 'HB-5001', 'HG-TABLE', '식탁 4인용', 1, 450000),
  (3, 'HB-5002', 'DS-BOX-L', '스티로폼 박스(대)', 40, 2900),
  (4, 'HB-5002', 'DS-TAPE', '테이프(48mm)', 40, 900),
  (5, 'HB-5002', 'DS-BOX-S', '포장박스(소)', 100, 850),
  (6, 'HB-5003', 'OR-STAND', '노트북 거치대', 1, 35000),
  (7, 'HB-5003', 'OR-EARBUD', '무선 이어폰', 1, 89000),
  (8, 'HB-5004', 'DS-BOX-L', '스티로폼 박스(대)', 40, 2900),
  (9, 'HB-5004', 'DS-TAPE', '테이프(48mm)', 20, 900),
  (10, 'HB-5005', 'DS-BOX-S', '포장박스(소)', 20, 850),
  (11, 'HB-5006', 'BD-SHRIMP', '냉동새우 1kg', 1, 18000),
  (12, 'HB-5006', 'BD-ICE', '아이스팩', 40, 300),
  (13, 'HB-5007', 'BD-SHRIMP', '냉동새우 1kg', 1, 18000),
  (14, 'HB-5008', 'OR-CABLE', 'USB-C 케이블', 10, 9000),
  (15, 'HB-5008', 'OR-EARBUD', '무선 이어폰', 5, 89000),
  (16, 'HB-5009', 'OR-STAND', '노트북 거치대', 5, 35000),
  (17, 'HB-5009', 'OR-EARBUD', '무선 이어폰', 2, 89000),
  (18, 'HB-5009', 'OR-CABLE', 'USB-C 케이블', 5, 9000),
  (19, 'HB-5010', 'BD-ICE', '아이스팩', 100, 300),
  (20, 'HB-5011', 'DS-BOX-L', '스티로폼 박스(대)', 5, 2900),
  (21, 'HB-5012', 'DS-BOX-S', '포장박스(소)', 20, 850),
  (22, 'HB-5012', 'DS-TAPE', '테이프(48mm)', 20, 900),
  (23, 'HB-5012', 'DS-BOX-L', '스티로폼 박스(대)', 5, 2900),
  (24, 'HB-5013', 'PR-KIMCHI', '포기김치 5kg', 5, 32000),
  (25, 'HB-5013', 'PR-RICE', '쌀 10kg', 3, 38000),
  (26, 'HB-5014', 'OR-CABLE', 'USB-C 케이블', 20, 9000),
  (27, 'HB-5015', 'DS-BOX-S', '포장박스(소)', 40, 850),
  (28, 'HB-5016', 'DS-BOX-S', '포장박스(소)', 100, 850),
  (29, 'HB-5017', 'BD-SHRIMP', '냉동새우 1kg', 2, 18000),
  (30, 'HB-5018', 'OR-EARBUD', '무선 이어폰', 1, 89000),
  (31, 'HB-5018', 'OR-STAND', '노트북 거치대', 1, 35000),
  (32, 'HB-5019', 'OR-EARBUD', '무선 이어폰', 3, 89000),
  (33, 'HB-5019', 'OR-CABLE', 'USB-C 케이블', 20, 9000),
  (34, 'HB-5020', 'OR-STAND', '노트북 거치대', 2, 35000),
  (35, 'HB-5021', 'BD-SHRIMP', '냉동새우 1kg', 2, 18000),
  (36, 'HB-5022', 'BD-SQUID', '손질오징어 2kg', 1, 24000),
  (37, 'HB-5022', 'BD-ICE', '아이스팩', 100, 300),
  (38, 'HB-5022', 'BD-SHRIMP', '냉동새우 1kg', 3, 18000),
  (39, 'HB-5023', 'BD-SQUID', '손질오징어 2kg', 3, 24000),
  (40, 'HB-5024', 'BD-ICE', '아이스팩', 100, 300),
  (41, 'HB-5025', 'DS-BOX-S', '포장박스(소)', 20, 850),
  (42, 'HB-5025', 'DS-BOX-L', '스티로폼 박스(대)', 5, 2900),
  (43, 'HB-5026', 'DS-TAPE', '테이프(48mm)', 100, 900),
  (44, 'HB-5027', 'DS-BOX-S', '포장박스(소)', 100, 850),
  (45, 'HB-5028', 'HG-TABLE', '식탁 4인용', 1, 450000),
  (46, 'HB-5028', 'HG-CHAIR', '원목 의자', 1, 120000),
  (47, 'HB-5029', 'OR-EARBUD', '무선 이어폰', 2, 89000),
  (48, 'HB-5029', 'OR-STAND', '노트북 거치대', 3, 35000),
  (49, 'HB-5030', 'BD-SQUID', '손질오징어 2kg', 2, 24000),
  (50, 'HB-5030', 'BD-ICE', '아이스팩', 40, 300),
  (51, 'HB-5031', 'BD-SQUID', '손질오징어 2kg', 3, 24000),
  (52, 'HB-5031', 'BD-SHRIMP', '냉동새우 1kg', 5, 18000),
  (53, 'HB-5032', 'BD-SQUID', '손질오징어 2kg', 1, 24000),
  (54, 'HB-5032', 'BD-ICE', '아이스팩', 20, 300),
  (55, 'HB-5033', 'PR-KIMCHI', '포기김치 5kg', 1, 32000),
  (56, 'HB-5033', 'PR-RICE', '쌀 10kg', 3, 38000),
  (57, 'HB-5034', 'DS-BOX-S', '포장박스(소)', 20, 850),
  (58, 'HB-5034', 'DS-BOX-L', '스티로폼 박스(대)', 20, 2900),
  (59, 'HB-5035', 'DS-TAPE', '테이프(48mm)', 20, 900),
  (60, 'HB-5035', 'DS-BOX-L', '스티로폼 박스(대)', 10, 2900),
  (61, 'HB-5036', 'HG-TABLE', '식탁 4인용', 3, 450000),
  (62, 'HB-5037', 'DS-TAPE', '테이프(48mm)', 40, 900),
  (63, 'HB-5037', 'DS-BOX-L', '스티로폼 박스(대)', 20, 2900),
  (64, 'HB-5037', 'DS-BOX-S', '포장박스(소)', 20, 850),
  (65, 'HB-5038', 'HG-CHAIR', '원목 의자', 3, 120000),
  (66, 'HB-5039', 'OR-EARBUD', '무선 이어폰', 2, 89000),
  (67, 'HB-5039', 'OR-CABLE', 'USB-C 케이블', 10, 9000),
  (68, 'HB-5039', 'OR-STAND', '노트북 거치대', 1, 35000),
  (69, 'HB-5040', 'HG-SOFA3', '소파 3인용', 3, 890000);

INSERT INTO shipments (shipment_id, order_id, warehouse_id, driver_id, status, shipped_at, delivered_at, fail_reason) VALUES
  (7001, 'HB-5001', 'WH-GGI', 'D05', 'DELIVERED', '2026-04-13T14:19:05+09:00', '2026-04-14T13:07:26+09:00', NULL),
  (7002, 'HB-5001', 'WH-GGI', 'D05', 'DELIVERED', '2026-04-14T00:12:51+09:00', '2026-04-15T11:34:50+09:00', NULL),
  (7003, 'HB-5002', 'WH-BSN', 'D09', 'DELIVERED', '2026-04-13T22:07:35+09:00', '2026-04-14T12:42:57+09:00', NULL),
  (7004, 'HB-5003', 'WH-GGI', 'D05', 'DELIVERED', '2026-04-13T17:51:23+09:00', '2026-04-14T13:58:27+09:00', NULL),
  (7005, 'HB-5004', 'WH-BSN', 'D14', 'DELIVERED', '2026-04-13T20:16:16+09:00', '2026-04-15T14:04:46+09:00', NULL),
  (7006, 'HB-5005', 'WH-BSN', 'D11', 'DELIVERED', '2026-04-13T20:39:01+09:00', '2026-04-14T10:23:34+09:00', NULL),
  (7007, 'HB-5006', 'WH-GGI', 'D05', 'DELIVERED', '2026-04-13T16:59:30+09:00', '2026-04-15T10:12:55+09:00', NULL),
  (7008, 'HB-5008', 'WH-ICN', 'D16', 'DELIVERED', '2026-04-13T13:27:59+09:00', '2026-04-15T12:26:31+09:00', NULL),
  (7009, 'HB-5009', 'WH-BSN', 'D09', 'DELIVERED', '2026-04-14T20:17:26+09:00', '2026-04-15T10:51:23+09:00', NULL),
  (7010, 'HB-5010', 'WH-BSN', 'D11', 'DELIVERED', '2026-04-14T16:33:06+09:00', '2026-04-15T11:52:09+09:00', NULL),
  (7011, 'HB-5011', 'WH-BSN', 'D11', 'DELIVERED', '2026-04-15T00:36:34+09:00', '2026-04-16T15:06:10+09:00', NULL),
  (7012, 'HB-5012', 'WH-BSN', 'D14', 'DELIVERED', '2026-04-14T14:45:27+09:00', '2026-04-15T09:58:22+09:00', NULL),
  (7013, 'HB-5013', 'WH-BSN', 'D11', 'DELIVERED', '2026-04-14T18:07:16+09:00', '2026-04-16T12:12:31+09:00', NULL),
  (7014, 'HB-5014', 'WH-GGI', 'D05', 'DELIVERED', '2026-04-14T21:12:00+09:00', '2026-04-15T10:10:19+09:00', NULL),
  (7015, 'HB-5015', 'WH-BSN', 'D11', 'DELIVERED', '2026-04-14T11:14:50+09:00', '2026-04-15T09:20:55+09:00', NULL),
  (7016, 'HB-5016', 'WH-ICN', 'D07', 'DELIVERED', '2026-04-14T19:30:32+09:00', '2026-04-15T07:12:59+09:00', NULL),
  (7017, 'HB-5017', 'WH-BSN', 'D09', 'DELIVERED', '2026-04-15T19:57:08+09:00', '2026-04-16T13:22:04+09:00', NULL),
  (7018, 'HB-5018', 'WH-BSN', 'D09', 'DELIVERED', '2026-04-15T12:35:49+09:00', '2026-04-17T14:03:49+09:00', NULL),
  (7019, 'HB-5019', 'WH-BSN', 'D11', 'DELIVERED', '2026-04-15T22:49:18+09:00', '2026-04-16T12:24:12+09:00', NULL),
  (7020, 'HB-5021', 'WH-BSN', 'D09', 'DELIVERED', '2026-04-15T18:26:50+09:00', '2026-04-16T14:29:52+09:00', NULL),
  (7021, 'HB-5022', 'WH-BSN', 'D11', 'RETURNED', '2026-04-15T12:00:34+09:00', NULL, '파손'),
  (7022, 'HB-5023', 'WH-ICN', 'D07', 'FAILED', '2026-04-15T13:45:05+09:00', NULL, '파손'),
  (7023, 'HB-5024', 'WH-ICN', 'D01', 'DELIVERED', '2026-04-16T00:02:42+09:00', '2026-04-17T10:06:19+09:00', NULL),
  (7024, 'HB-5025', 'WH-BSN', 'D11', 'FAILED', '2026-04-17T15:28:58+09:00', NULL, '부재'),
  (7025, 'HB-5026', 'WH-BSN', 'D11', 'DELIVERED', '2026-04-17T22:33:29+09:00', '2026-04-18T11:31:48+09:00', NULL),
  (7026, 'HB-5027', 'WH-BSN', 'D09', 'FAILED', '2026-04-17T22:39:07+09:00', NULL, '지연'),
  (7027, 'HB-5028', 'WH-BSN', 'D14', 'DELIVERED', '2026-04-17T15:44:19+09:00', '2026-04-18T12:56:03+09:00', NULL),
  (7028, 'HB-5028', 'WH-BSN', 'D14', 'DELIVERED', '2026-04-17T21:39:32+09:00', '2026-04-18T09:11:33+09:00', NULL),
  (7029, 'HB-5029', 'WH-BSN', 'D14', 'DELIVERED', '2026-04-17T18:34:00+09:00', '2026-04-18T15:02:29+09:00', NULL),
  (7030, 'HB-5030', 'WH-BSN', 'D11', 'DELIVERED', '2026-04-17T16:47:01+09:00', '2026-04-19T11:52:43+09:00', NULL),
  (7031, 'HB-5031', 'WH-ICN', 'D16', 'DELIVERED', '2026-04-17T21:48:14+09:00', '2026-04-18T08:34:41+09:00', NULL),
  (7032, 'HB-5032', 'WH-BSN', 'D09', 'DELIVERED', '2026-04-17T20:43:30+09:00', '2026-04-18T14:02:10+09:00', NULL),
  (7033, 'HB-5033', 'WH-GGI', 'D05', 'DELIVERED', '2026-04-18T21:44:35+09:00', '2026-04-19T12:34:43+09:00', NULL),
  (7034, 'HB-5035', 'WH-BSN', 'D11', 'DELIVERED', '2026-04-18T15:32:13+09:00', '2026-04-19T10:06:09+09:00', NULL),
  (7035, 'HB-5036', 'WH-BSN', 'D09', 'DELIVERED', '2026-04-18T16:40:36+09:00', '2026-04-19T12:07:27+09:00', NULL),
  (7036, 'HB-5037', 'WH-BSN', NULL, 'RECEIVED', NULL, NULL, NULL),
  (7037, 'HB-5038', 'WH-ICN', 'D01', 'OUT_FOR_DELIVERY', '2026-04-18T17:19:16+09:00', NULL, NULL),
  (7038, 'HB-5039', 'WH-BSN', 'D14', 'SHIPPED', '2026-04-18T17:51:16+09:00', NULL, NULL),
  (7039, 'HB-5040', 'WH-ICN', NULL, 'PICKED', NULL, NULL, NULL);
