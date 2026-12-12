"""마크다운 표를 헤더+행 청크로 바꾸고 질문에 맞는 행을 찾는다.

표 전체를 한 덩어리로 만들지 않아 인용과 셀 정확도를 높인다.
"""

TABLE = """| 연차 | 월 요금 | 계약 기간 |
|---|---|---|
| 1년차 | 90,000 | 12개월 |
| 2년차 | 105,000 | 12개월 |
| 3년차 | 120,000 | 24개월 |
| 4년차 | 135,000 | 24개월 |"""


def parse_table(markdown):
    lines = [line.strip() for line in markdown.strip().splitlines() if line.strip()]
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in lines]
    header = rows[0]
    body = [row for row in rows[2:] if len(row) == len(header)]
    return header, body


def to_chunks(title, header, body):
    chunks = []
    for index, row in enumerate(body, start=1):
        parts = [f"표: {title}"] + [f"{key}: {value}" for key, value in zip(header, row)]
        chunks.append({"id": f"{title}#r{index}", "text": " | ".join(parts), "cells": dict(zip(header, row))})
    return chunks


def tokens(text):
    return {w for w in text.replace("|", " ").replace(",", "").lower().split() if len(w) >= 2}


header, body = parse_table(TABLE)
chunks = to_chunks("2026 요금제", header, body)

print("[1] 헤더", header)
print("[2] 행 수", len(body))

print("\n[3] 청크")
for chunk in chunks:
    print(f"  {chunk['id']}: {chunk['text']}")

query = "3년차 월 요금"
q = tokens(query)
ranked = sorted(chunks, key=lambda c: (-len(q & tokens(c["text"])), c["id"]))

print(f"\n[4] 질의: {query}")
for chunk in ranked[:2]:
    print(f"  {chunk['id']} score={len(q & tokens(chunk['text']))} cells={chunk['cells']}")

print("\n[5] 읽을 것")
print("  - 헤더를 각 행에 붙여야 '월 요금'이 무엇인지 유지된다.")
print("  - 행 단위 청크는 표 1, 3행처럼 정확히 인용할 수 있다.")
print("  - 숫자는 메타데이터로도 저장해 필터·집계에 쓴다.")
print("  - 병합 셀·다단 헤더는 별도 처리가 필요하다.")
