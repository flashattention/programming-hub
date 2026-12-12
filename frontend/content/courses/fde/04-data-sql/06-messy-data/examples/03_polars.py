"""예제 3: 같은 데이터를 Polars 로 빠르게 훑기

- Polars: 컬럼 지향 DataFrame, 지연 평가(lazy)로 큰 파일을 다룰 때 유리
- DuckDB 는 본문에서 코드로 다룹니다. 샌드박스의 주소 공간 제한 때문에
  실행 예제에서는 연결하지 않습니다.
"""

from pathlib import Path

import polars as pl

path = Path("data/messy_orders.csv")

df = pl.read_csv(path)
print(df.select(pl.len().alias("rows"), pl.col("order_id").n_unique().alias("orders")))

print(
    df.group_by("status")
    .agg(pl.len().alias("n"))
    .sort("status")
)

print("\n=== 정리 후 상태만 묶기 (대소문자 통일) ===")
print(
    df.with_columns(pl.col("status").str.to_uppercase())
    .group_by("status")
    .agg(pl.len().alias("n"))
    .sort("status")
)
