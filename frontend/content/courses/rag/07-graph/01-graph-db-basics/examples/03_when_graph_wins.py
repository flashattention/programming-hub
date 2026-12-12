"""관계형 조인과 그래프 순회의 중간 결과 크기를 비교한다.

숫자는 설명을 위한 가정이다. 실제 성능은 데이터 분포·인덱스·엔진에 따라 달라진다.
"""

# 설명을 위한 가정: 100만 고객, 500만 주문, 20만 제품, 5만 부품
CUSTOMERS = 1_000_000
ORDERS = 5_000_000
PRODUCTS = 200_000
PARTS = 50_000

# 한 고객의 주문 3건, 한 주문의 제품 4개, 한 제품의 부품 12개라고 가정
orders_per_customer = 3
products_per_order = 4
parts_per_product = 12

print("[1] 관계형 조인의 중간 결과 — 좁은 질문")
rows = 1
steps = [
    ("고객 1명 선택", 1),
    ("그 고객의 주문 조인", orders_per_customer),
    ("주문의 제품 조인", products_per_order),
    ("제품의 부품 조인", parts_per_product),
]
for label, factor in steps:
    rows *= factor
    print(f"  {label:<20} 예상 행 {rows:>5}")

print("\n[2] 그래프 순회의 전선 — 같은 질문")
frontier = 1
for label, factor, cap in [
    ("고객", 1, None),
    ("주문", orders_per_customer, None),
    ("제품", products_per_order, None),
    ("부품", parts_per_product, None),
]:
    frontier *= factor
    limited = min(frontier, 100) if cap else frontier
    print(f"  {label:<8} 전선 {frontier:>5}  (결과 상한 적용 시 {limited})")

print("\n[3] 전체 집계 — 그래프가 불리한 질문")
print(f"  전체 주문 금액 합계: 주문 {ORDERS:,}건을 모두 읽어야 한다.")
print("  그래프 DB에서도 전체 스캔은 필요하다. 이때는 컬럼형·관계형 엔진이 낫다.")

print("\n[4] 판단 기준")
print("  - 시작점이 좁고 관계를 몇 홉만 따라가면 그래프 순회가 유리하다.")
print("  - 전체 행을 집계하거나 정형 리포트를 만들면 관계형·분석 엔진이 유리하다.")
print("  - 같은 서비스에서도 질문별로 저장소를 나누는 것이 현실적이다.")
print("  - 위 숫자는 가정이다. 실제 도입 전에는 자기 데이터로 측정해야 한다.")
